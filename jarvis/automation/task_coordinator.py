"""Central coordinator for validated, permission-gated multi-device tasks.

Planning and preflight happen before execution. Independent nodes run concurrently;
dependent waves run only after the preceding wave succeeds.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from threading import RLock
from uuid import uuid4

from jarvis.automation.task_graph import TaskGraph, TaskGraphValidator


class TaskCoordinator:
    def __init__(self, device_registry, runtime_registry, *, max_workers: int = 8,
                 max_nodes: int = 64):
        if max_workers < 1:
            raise ValueError("max_workers must be positive")
        self.devices = device_registry
        self.runtimes = runtime_registry
        self.max_workers = min(max_workers, 16)
        self.validator = TaskGraphValidator(max_nodes=max_nodes)
        self._lock = RLock()

    def _preflight(self, graph, approved_node_ids):
        validated = self.validator.validate(graph)
        nodes = [node for wave in validated.waves for node in wave]
        required = {node.node_id for node in nodes if node.requires_confirmation}
        missing = required - approved_node_ids
        if missing:
            raise PermissionError(
                "Explicit approval is required for every operation; "
                f"unapproved nodes: {', '.join(sorted(missing))}"
            )

        prepared = {}
        # Validate every target before the first external operation is invoked.
        for node in nodes:
            device = self.devices.get(node.device_id)
            if not device or not device["paired"]:
                raise PermissionError(f"Target device is not paired: {node.device_id}")
            if device["connection_status"] != "online":
                raise ConnectionError(f"Target device is offline: {node.device_id}")
            if node.capability not in device["capabilities"]:
                raise PermissionError(
                    f"Capability is not declared by target device: {node.node_id}"
                )
            adapter = self.runtimes.get(device["platform"])
            if adapter is None:
                raise RuntimeError(f"No runtime adapter installed for {device['platform']}")
            if node.capability not in getattr(adapter, "capabilities", ()):
                raise PermissionError(
                    f"Capability is not implemented by adapter: {node.node_id}"
                )
            prepared[node.node_id] = (node, adapter)
        return validated, prepared

    def execute(self, graph: TaskGraph, *, approved_node_ids=()) -> dict:
        """Execute only a fully approved graph against paired, online devices."""
        approved = set(approved_node_ids)
        validated, prepared = self._preflight(graph, approved)
        task_id = str(uuid4())
        results = []
        completed_ids = set()
        failed = False

        for wave in validated.waves:
            if failed:
                break
            with ThreadPoolExecutor(
                max_workers=min(self.max_workers, len(wave))
            ) as pool:
                futures = {
                    pool.submit(
                        adapter.invoke, node.device_id, node.capability, node.parameters
                    ): node
                    for node, adapter in (prepared[item.node_id] for item in wave)
                }
                wave_results = []
                for future in as_completed(futures):
                    node = futures[future]
                    try:
                        output = future.result()
                        if not isinstance(output, dict):
                            raise TypeError("Adapter result must be a structured object")
                        wave_results.append({
                            "node_id": node.node_id,
                            "device_id": node.device_id,
                            "capability": node.capability,
                            "status": "completed",
                            "output": output,
                        })
                        completed_ids.add(node.node_id)
                    except Exception as exc:
                        wave_results.append({
                            "node_id": node.node_id,
                            "device_id": node.device_id,
                            "capability": node.capability,
                            "status": "failed",
                            "error": type(exc).__name__,
                        })
                        failed = True
                results.extend(sorted(wave_results, key=lambda item: item["node_id"]))

        finished = {item["node_id"] for item in results}
        for node in (node for wave in validated.waves for node in wave):
            if node.node_id not in finished:
                results.append({
                    "node_id": node.node_id,
                    "device_id": node.device_id,
                    "capability": node.capability,
                    "status": "blocked",
                    "reason": "A prerequisite operation did not complete",
                })

        failed_count = sum(item["status"] == "failed" for item in results)
        blocked_count = sum(item["status"] == "blocked" for item in results)
        return {
            "task_id": task_id,
            "goal": validated.goal,
            "status": "completed" if not failed_count and not blocked_count
                      else ("failed" if failed_count and not completed_ids
                            else "partial_failure"),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "total": len(prepared),
            "completed": len(completed_ids),
            "failed": failed_count,
            "blocked": blocked_count,
            "results": results,
        }

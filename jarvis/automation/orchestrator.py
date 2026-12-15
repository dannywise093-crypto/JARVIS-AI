"""Concurrent, permission-scoped orchestration across paired devices.

Only adapter handlers explicitly registered for a paired device/capability can run.
Every operation requires its own confirmation; no shell or arbitrary code path exists.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from threading import RLock
from collections.abc import Callable

from jarvis.devices.registry import DeviceRegistry


@dataclass(frozen=True)
class DeviceOperation:
    device_id: str
    capability: str
    confirmed: bool = False


class MultiDeviceOrchestrator:
    def __init__(self, devices: DeviceRegistry, max_workers: int = 8,
                 max_operations: int = 32) -> None:
        if max_workers < 1 or max_operations < 1:
            raise ValueError("Concurrency and operation limits must be positive")
        self.devices = devices
        self.max_workers = min(max_workers, 16)
        self.max_operations = max_operations
        self._handlers: dict[tuple[str, str], Callable[[], str]] = {}
        self._lock = RLock()

    def register_handler(self, device_id: str, capability: str,
                         handler: Callable[[], str]) -> None:
        device = self.devices.get(device_id)
        if device is None or not device["paired"]:
            raise PermissionError("An explicitly paired device is required")
        if capability not in device["capabilities"]:
            raise PermissionError("Device has not declared this capability")
        if not callable(handler):
            raise ValueError("A callable adapter handler is required")
        key = (device_id, capability)
        with self._lock:
            if key in self._handlers:
                raise ValueError("A handler is already registered for this operation")
            self._handlers[key] = handler

    def execute_many(self, operations: list[DeviceOperation]) -> dict:
        if not operations or len(operations) > self.max_operations:
            raise ValueError(f"Provide between 1 and {self.max_operations} operations")
        prepared = []
        for operation in operations:
            if not operation.confirmed:
                raise PermissionError("Every operation requires explicit confirmation")
            device = self.devices.get(operation.device_id)
            if device is None or not device["paired"]:
                raise PermissionError(f"Device is not paired: {operation.device_id}")
            if operation.capability not in device["capabilities"]:
                raise PermissionError("Capability is not allowed on the target device")
            with self._lock:
                handler = self._handlers.get((operation.device_id, operation.capability))
            if handler is None:
                raise LookupError(
                    f"No installed adapter for {operation.device_id}:{operation.capability}"
                )
            prepared.append((operation, handler))

        results = []
        with ThreadPoolExecutor(max_workers=min(self.max_workers, len(prepared))) as pool:
            futures = {pool.submit(handler): operation for operation, handler in prepared}
            for future in as_completed(futures):
                operation = futures[future]
                try:
                    results.append({
                        "device_id": operation.device_id,
                        "capability": operation.capability,
                        "status": "completed",
                        "output": str(future.result()),
                    })
                except Exception as exc:
                    results.append({
                        "device_id": operation.device_id,
                        "capability": operation.capability,
                        "status": "failed",
                        "error": type(exc).__name__,
                    })
        return {
            "status": "completed" if all(r["status"] == "completed" for r in results)
                      else "partial_failure",
            "total": len(results),
            "completed": sum(r["status"] == "completed" for r in results),
            "failed": sum(r["status"] == "failed" for r in results),
            "results": results,
        }

"""Unified, read-only situational awareness snapshot for JARVIS."""
from collections import Counter
from datetime import datetime, timezone


class SituationalAwareness:
    """Aggregate live inventory, task lifecycle and installed capabilities.

    This module is observational only: it does not discover, pair or control devices.
    """

    def __init__(self, device_registry, task_store, capability_registry, event_store=None):
        self.devices = device_registry
        self.tasks = task_store
        self.capabilities = capability_registry
        self.events = event_store

    def snapshot(self, *, task_limit: int = 20) -> dict:
        devices = self.devices.list_devices()
        recent_tasks = self.tasks.list_recent(task_limit)
        device_states = Counter(
            device.get("connection_status", "unknown") for device in devices
        )
        task_states = Counter(task.get("status", "unknown") for task in recent_tasks)
        active_tasks = [
            {"id": task["id"], "goal": task["goal"], "status": task["status"],
             "updated_at": task["updated_at"]}
            for task in recent_tasks if task["status"] in {"planned", "running"}
        ]
        event_timeline = self.events.recent(20) if self.events else []
        return {
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "mode": "read_only_observation",
            "devices": {
                "total": len(devices),
                "online": device_states.get("online", 0),
                "offline": device_states.get("offline", 0),
                "inventory": devices,
            },
            "tasks": {
                "recent_count": len(recent_tasks),
                "by_status": dict(sorted(task_states.items())),
                "active": active_tasks,
                "recent": recent_tasks,
            },
            "events": {"recent_count": len(event_timeline), "recent": event_timeline},
            "capabilities": {
                "installed": self.capabilities.available(),
                "count": len(self.capabilities.available()),
            },
            "limitations": [
                "Only explicitly paired devices appear in inventory.",
                "Online state depends on authenticated heartbeat freshness.",
                "No automatic device discovery or remote control is performed.",
                "Task activity reflects locally stored task records.",
            ],
        }

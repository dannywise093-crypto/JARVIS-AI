from jarvis.automation.awareness import SituationalAwareness
from jarvis.automation.executor import CapabilityRegistry
from jarvis.devices.models import DeviceRecord
from jarvis.devices.registry import DeviceRegistry
from jarvis.memory.task_store import TaskStore


def test_awareness_aggregates_devices_tasks_and_capabilities(tmp_path):
    devices = DeviceRegistry(str(tmp_path / "devices.sqlite3"))
    devices.register_paired(DeviceRecord(
        device_id="phone-001", name="Phone", platform="android",
        adapter="android-native", paired=True, capabilities=("system.status",),
    ))
    devices.heartbeat("phone-001")
    tasks = TaskStore(str(tmp_path / "tasks.sqlite3"))
    task = tasks.create("Check status", {"steps": []})
    capabilities = CapabilityRegistry()
    capabilities.register("system.status", lambda: "online")

    snapshot = SituationalAwareness(devices, tasks, capabilities).snapshot()
    assert snapshot["mode"] == "read_only_observation"
    assert snapshot["devices"]["total"] == 1
    assert snapshot["devices"]["online"] == 1
    assert snapshot["tasks"]["active"][0]["id"] == task["id"]
    assert snapshot["capabilities"]["installed"] == ["system.status"]


def test_awareness_is_empty_and_bounded(tmp_path):
    devices = DeviceRegistry(str(tmp_path / "devices.sqlite3"))
    tasks = TaskStore(str(tmp_path / "tasks.sqlite3"))
    capabilities = CapabilityRegistry()
    snapshot = SituationalAwareness(devices, tasks, capabilities).snapshot(task_limit=0)
    assert snapshot["devices"]["total"] == 0
    assert snapshot["tasks"]["recent_count"] == 0
    assert snapshot["capabilities"]["count"] == 0

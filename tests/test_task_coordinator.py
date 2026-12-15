import pytest

from jarvis.automation.task_coordinator import TaskCoordinator
from jarvis.automation.task_graph import TaskGraph, TaskNode
from jarvis.devices.models import DeviceRecord
from jarvis.devices.registry import DeviceRegistry
from jarvis.runtime.registry import RuntimeRegistry


class FakeAdapter:
    platform = "linux"
    adapter_id = "test-linux"
    capabilities = ("device.status", "device.apps.list")

    def __init__(self):
        self.calls = []

    def invoke(self, device_id, capability, arguments):
        self.calls.append((device_id, capability, arguments))
        if arguments.get("fail"):
            raise RuntimeError("internal detail")
        return {"accepted": True, "capability": capability}


def setup():
    devices = DeviceRegistry()
    for device_id in ("laptop-01", "server-01"):
        devices.register_paired(DeviceRecord(
            device_id=device_id, name=device_id, platform="linux",
            adapter="test-linux", paired=True,
            capabilities=("device.status", "device.apps.list")
        ))
        devices.heartbeat(device_id)
    runtimes = RuntimeRegistry()
    adapter = FakeAdapter()
    runtimes.register(adapter)
    return devices, runtimes, adapter


def test_executes_parallel_wave_then_dependent_wave():
    devices, runtimes, adapter = setup()
    coordinator = TaskCoordinator(devices, runtimes)
    graph = TaskGraph("Check systems", (
        TaskNode("phone-check", "laptop-01", "device.status"),
        TaskNode("server-check", "server-01", "device.status"),
        TaskNode("summary", "laptop-01", "device.apps.list",
                 depends_on=("phone-check", "server-check")),
    ))
    result = coordinator.execute(
        graph, approved_node_ids={"phone-check", "server-check", "summary"}
    )
    assert result["status"] == "completed"
    assert result["completed"] == 3
    assert len(adapter.calls) == 3


def test_requires_all_approvals_before_any_execution():
    devices, runtimes, adapter = setup()
    graph = TaskGraph("Check", (
        TaskNode("one", "laptop-01", "device.status"),
        TaskNode("two", "server-01", "device.status"),
    ))
    with pytest.raises(PermissionError):
        TaskCoordinator(devices, runtimes).execute(
            graph, approved_node_ids={"one"}
        )
    assert adapter.calls == []


def test_preflight_rejects_offline_target_before_execution():
    devices, runtimes, adapter = setup()
    graph = TaskGraph("Check", (
        TaskNode("one", "laptop-01", "device.status"),
        TaskNode("two", "server-01", "device.status"),
    ))
    # Use a fresh un-heartbeated device as the second target.
    devices.register_paired(DeviceRecord(
        device_id="offline-01", name="offline", platform="linux",
        adapter="test-linux", paired=True, capabilities=("device.status",)
    ))
    graph = TaskGraph("Check", (
        TaskNode("one", "laptop-01", "device.status"),
        TaskNode("two", "offline-01", "device.status"),
    ))
    with pytest.raises(ConnectionError):
        TaskCoordinator(devices, runtimes).execute(
            graph, approved_node_ids={"one", "two"}
        )
    assert adapter.calls == []


def test_failure_blocks_dependent_waves_and_hides_exception_details():
    devices, runtimes, adapter = setup()
    graph = TaskGraph("Run", (
        TaskNode("first", "laptop-01", "device.status", parameters={"fail": True}),
        TaskNode("second", "server-01", "device.status"),
        TaskNode("dependent", "laptop-01", "device.apps.list",
                 depends_on=("first",)),
    ))
    result = TaskCoordinator(devices, runtimes).execute(
        graph, approved_node_ids={"first", "second", "dependent"}
    )
    states = {item["node_id"]: item["status"] for item in result["results"]}
    assert states == {"first": "failed", "second": "completed", "dependent": "blocked"}
    assert "internal detail" not in str(result)
    assert result["status"] == "partial_failure"


def test_rejects_non_dictionary_adapter_result():
    devices, runtimes, adapter = setup()
    adapter.invoke = lambda *args: "unsafe unstructured result"
    graph = TaskGraph("Check", (TaskNode("one", "laptop-01", "device.status"),))
    result = TaskCoordinator(devices, runtimes).execute(
        graph, approved_node_ids={"one"}
    )
    assert result["failed"] == 1

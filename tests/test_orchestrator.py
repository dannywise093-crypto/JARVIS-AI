import pytest

from jarvis.devices.models import DeviceRecord
from jarvis.devices.registry import DeviceRegistry
from jarvis.automation.orchestrator import DeviceOperation, MultiDeviceOrchestrator


def paired(registry, device_id, capabilities):
    registry.register_paired(DeviceRecord(
        device_id=device_id, name=device_id, platform="android",
        adapter="android-companion", paired=True, capabilities=tuple(capabilities)
    ))


def test_executes_multiple_capabilities_across_devices():
    devices = DeviceRegistry()
    paired(devices, "phone-001", ["device.status", "device.apps.list"])
    paired(devices, "tablet-001", ["device.status"])
    orchestrator = MultiDeviceOrchestrator(devices, max_workers=4)
    orchestrator.register_handler("phone-001", "device.status", lambda: "phone online")
    orchestrator.register_handler("phone-001", "device.apps.list", lambda: "apps listed")
    orchestrator.register_handler("tablet-001", "device.status", lambda: "tablet online")

    result = orchestrator.execute_many([
        DeviceOperation("phone-001", "device.status", True),
        DeviceOperation("phone-001", "device.apps.list", True),
        DeviceOperation("tablet-001", "device.status", True),
    ])
    assert result["status"] == "completed"
    assert result["completed"] == 3
    assert {item["device_id"] for item in result["results"]} == {"phone-001", "tablet-001"}


def test_batch_requires_confirmation_for_every_operation():
    devices = DeviceRegistry()
    paired(devices, "phone-001", ["device.status"])
    orchestrator = MultiDeviceOrchestrator(devices)
    orchestrator.register_handler("phone-001", "device.status", lambda: "ok")
    with pytest.raises(PermissionError):
        orchestrator.execute_many([DeviceOperation("phone-001", "device.status")])


def test_batch_rejects_capability_not_declared_by_device():
    devices = DeviceRegistry()
    paired(devices, "phone-001", ["device.status"])
    orchestrator = MultiDeviceOrchestrator(devices)
    with pytest.raises(PermissionError):
        orchestrator.register_handler("phone-001", "device.apps.list", lambda: "no")


def test_batch_reports_partial_failure_without_losing_other_results():
    devices = DeviceRegistry()
    paired(devices, "phone-001", ["device.status", "device.apps.list"])
    orchestrator = MultiDeviceOrchestrator(devices)
    orchestrator.register_handler("phone-001", "device.status", lambda: "ok")
    def fail():
        raise RuntimeError("private adapter detail")
    orchestrator.register_handler("phone-001", "device.apps.list", fail)
    result = orchestrator.execute_many([
        DeviceOperation("phone-001", "device.status", True),
        DeviceOperation("phone-001", "device.apps.list", True),
    ])
    assert result["status"] == "partial_failure"
    assert result["completed"] == 1
    assert result["failed"] == 1
    assert "private adapter detail" not in str(result)


def test_batch_operation_limit():
    devices = DeviceRegistry()
    orchestrator = MultiDeviceOrchestrator(devices, max_operations=2)
    with pytest.raises(ValueError):
        orchestrator.execute_many([
            DeviceOperation("x", "a.b", True),
            DeviceOperation("x", "a.b", True),
            DeviceOperation("x", "a.b", True),
        ])

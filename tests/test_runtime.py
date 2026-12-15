import pytest

from jarvis.devices.models import DeviceRecord
from jarvis.devices.registry import DeviceRegistry
from jarvis.runtime.manager import RuntimeManager
from jarvis.runtime.registry import RuntimeRegistry


class FakeAdapter:
    platform = "linux"
    adapter_id = "linux-test"
    capabilities = ("device.status",)

    def __init__(self):
        self.calls = []

    def connect(self, device_id):
        return {"connected": True}

    def disconnect(self, device_id):
        return None

    def status(self, device_id):
        return {"state": "ready"}

    def invoke(self, device_id, capability, arguments):
        self.calls.append((device_id, capability, arguments))
        return {"ok": True}


def setup():
    devices = DeviceRegistry()
    devices.register_paired(DeviceRecord(
        device_id="linux-host-01", name="Linux host", platform="linux",
        adapter="linux-test", paired=True, capabilities=("device.status",),
    ))
    devices.heartbeat("linux-host-01")
    runtimes = RuntimeRegistry()
    return devices, runtimes


def test_platform_inventory_does_not_claim_uninstalled_adapters():
    _, runtimes = setup()
    inventory = runtimes.inventory()
    assert len(inventory) == len(runtimes.inventory())
    assert all(not item["installed"] for item in inventory)


def test_registry_accepts_platform_independent_adapters():
    _, runtimes = setup()
    adapter = FakeAdapter()
    runtimes.register(adapter)
    assert runtimes.get("linux") is adapter
    assert next(x for x in runtimes.inventory() if x["platform"] == "linux")["installed"]


def test_registry_rejects_duplicate_or_unknown_platform():
    _, runtimes = setup()
    runtimes.register(FakeAdapter())
    with pytest.raises(ValueError):
        runtimes.register(FakeAdapter())
    class Unknown(FakeAdapter):
        platform = "unknown"
    with pytest.raises(ValueError):
        runtimes.register(Unknown())


def test_dispatch_requires_confirmation_and_online_paired_device():
    devices, runtimes = setup()
    adapter = FakeAdapter()
    runtimes.register(adapter)
    manager = RuntimeManager(devices, runtimes)
    with pytest.raises(PermissionError):
        manager.invoke(device_id="linux-host-01", capability="device.status", arguments={}, confirmed=False)
    assert manager.invoke(device_id="linux-host-01", capability="device.status",
                          arguments={"detail": "basic"}, confirmed=True) == {"ok": True}
    assert len(adapter.calls) == 1


def test_dispatch_denies_unimplemented_capability():
    devices, runtimes = setup()
    adapter = FakeAdapter()
    runtimes.register(adapter)
    manager = RuntimeManager(devices, runtimes)
    with pytest.raises(PermissionError):
        manager.invoke(device_id="linux-host-01", capability="device.reboot", arguments={}, confirmed=True)


def test_dispatch_denies_missing_adapter():
    devices, runtimes = setup()
    manager = RuntimeManager(devices, runtimes)
    with pytest.raises(RuntimeError):
        manager.invoke(device_id="linux-host-01", capability="device.status", arguments={}, confirmed=True)

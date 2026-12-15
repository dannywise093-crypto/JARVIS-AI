import pytest

from jarvis.devices.models import DeviceRecord
from jarvis.devices.registry import DeviceRegistry


def device(**changes):
    values = dict(
        device_id="android-phone-01",
        name="Danny phone",
        platform="android",
        adapter="android-companion",
        paired=True,
        capabilities=("device.status", "device.apps.list"),
    )
    values.update(changes)
    return DeviceRecord(**values)


def test_registry_accepts_explicitly_paired_device():
    registry = DeviceRegistry()
    registry.register_paired(device())
    result = registry.get("android-phone-01")
    assert result["platform"] == "android"
    assert result["paired"] is True
    assert "device.status" in result["capabilities"]


def test_registry_rejects_unpaired_device():
    with pytest.raises(PermissionError):
        DeviceRegistry().register_paired(device(paired=False))


def test_registry_rejects_duplicate_device():
    registry = DeviceRegistry()
    registry.register_paired(device())
    with pytest.raises(ValueError):
        registry.register_paired(device())


def test_registry_rejects_invalid_device_id():
    with pytest.raises(ValueError):
        DeviceRegistry().register_paired(device(device_id="bad id"))


def test_registry_starts_empty_and_does_not_discover_devices():
    assert DeviceRegistry().list_devices() == []


def test_heartbeat_updates_last_seen():
    registry = DeviceRegistry()
    registry.register_paired(device())
    result = registry.heartbeat("android-phone-01")
    assert result["last_seen"] is not None

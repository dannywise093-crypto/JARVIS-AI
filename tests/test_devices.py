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


def test_registry_persists_devices_across_instances(tmp_path):
    database = str(tmp_path / "devices.sqlite3")
    first = DeviceRegistry(database_path=database)
    first.register_paired(device())
    second = DeviceRegistry(database_path=database)
    result = second.get("android-phone-01")
    assert result["name"] == "Danny phone"
    assert result["connection_status"] == "offline"


def test_heartbeat_marks_device_online():
    registry = DeviceRegistry(offline_after_seconds=90)
    registry.register_paired(device())
    result = registry.heartbeat("android-phone-01")
    assert result["connection_status"] == "online"


def test_old_heartbeat_marks_device_offline():
    registry = DeviceRegistry(offline_after_seconds=30)
    registry.register_paired(device(last_seen="2000-01-01T00:00:00+00:00"))
    assert registry.get("android-phone-01")["connection_status"] == "offline"

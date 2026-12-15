import pytest

from jarvis.devices.models import DeviceRecord
from jarvis.devices.pairing import PairingManager
from jarvis.devices.registry import DeviceRegistry


def candidate(**changes):
    values = dict(
        device_id="android-phone-02",
        name="Danny Android",
        platform="android",
        adapter="android-companion",
        paired=False,
        capabilities=("device.status",),
    )
    values.update(changes)
    return DeviceRecord(**values)


def test_pairing_requires_owner_approval_and_returns_one_time_token():
    registry = DeviceRegistry()
    manager = PairingManager(registry)
    request = manager.request(candidate())
    assert registry.list_devices() == []
    approved = manager.approve(request["request_id"], request["verification_code"])
    token = approved["device_access_token"]
    assert approved["device"]["paired"] is True
    assert manager.authenticate("android-phone-02", token)
    assert not manager.authenticate("android-phone-02", "wrong-token")


def test_pairing_rejects_wrong_code_and_consumes_request():
    manager = PairingManager(DeviceRegistry())
    request = manager.request(candidate())
    with pytest.raises(PermissionError):
        manager.approve(request["request_id"], "000000" if request["verification_code"] != "000000" else "000001")
    with pytest.raises(ValueError):
        manager.approve(request["request_id"], request["verification_code"])


def test_pairing_rejects_reuse_of_request():
    manager = PairingManager(DeviceRegistry())
    request = manager.request(candidate())
    manager.approve(request["request_id"], request["verification_code"])
    with pytest.raises(ValueError):
        manager.approve(request["request_id"], request["verification_code"])

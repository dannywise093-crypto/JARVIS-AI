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
    challenge = manager.owner_details(request["request_id"])
    approved = manager.approve(request["request_id"], challenge["verification_code"])
    token = approved["device_access_token"]
    assert approved["device"]["paired"] is True
    assert manager.authenticate("android-phone-02", token)
    assert not manager.authenticate("android-phone-02", "wrong-token")


def test_pairing_rejects_wrong_code_but_allows_limited_retry():
    manager = PairingManager(DeviceRegistry())
    request = manager.request(candidate())
    code = manager.owner_details(request["request_id"])["verification_code"]
    wrong = "000000" if code != "000000" else "000001"
    with pytest.raises(PermissionError):
        manager.approve(request["request_id"], wrong)
    approved = manager.approve(request["request_id"], code)
    assert approved["device"]["paired"] is True


def test_pairing_rejects_reuse_of_request():
    manager = PairingManager(DeviceRegistry())
    request = manager.request(candidate())
    manager.approve(request["request_id"], manager.owner_details(request["request_id"])["verification_code"])
    with pytest.raises(ValueError):
        manager.approve(request["request_id"], manager.owner_details(request["request_id"])["verification_code"])


def test_pairing_locks_after_maximum_failed_attempts():
    manager = PairingManager(DeviceRegistry(), max_attempts=2)
    request = manager.request(candidate())
    code = manager.owner_details(request["request_id"])["verification_code"]
    wrong = "000000" if code != "000000" else "000001"
    for _ in range(2):
        with pytest.raises(PermissionError):
            manager.approve(request["request_id"], wrong)
    with pytest.raises(ValueError):
        manager.approve(request["request_id"], manager.owner_details(request["request_id"])["verification_code"])


def test_revocation_removes_device_and_invalidates_credential():
    registry = DeviceRegistry()
    manager = PairingManager(registry)
    request = manager.request(candidate())
    approved = manager.approve(
        request["request_id"], manager.owner_details(request["request_id"])["verification_code"]
    )
    token = approved["device_access_token"]

    assert manager.authenticate("android-phone-02", token)
    assert manager.revoke("android-phone-02") is True
    assert not manager.authenticate("android-phone-02", token)
    assert registry.get("android-phone-02") is None
    assert manager.revoke("android-phone-02") is False


def test_device_credentials_survive_registry_and_manager_restart(tmp_path):
    database = str(tmp_path / "devices.sqlite3")
    first_registry = DeviceRegistry(database_path=database)
    first_manager = PairingManager(first_registry)
    request = first_manager.request(candidate())
    approved = first_manager.approve(
        request["request_id"], first_manager.owner_details(request["request_id"])["verification_code"]
    )
    token = approved["device_access_token"]

    # A fresh manager and database connection represent a service restart.
    restarted_registry = DeviceRegistry(database_path=database)
    restarted_manager = PairingManager(restarted_registry)
    assert restarted_manager.authenticate("android-phone-02", token)

    assert restarted_manager.revoke("android-phone-02")
    assert not first_manager.authenticate("android-phone-02", token)

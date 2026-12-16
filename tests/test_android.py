import pytest
from fastapi.testclient import TestClient

from jarvis.devices.android import AndroidAppRegistry


def test_android_registry_only_prepares_allowlisted_packages():
    registry = AndroidAppRegistry(["com.android.settings"])
    request = registry.prepare_launch("com.android.settings")
    assert request["status"] == "prepared_not_executed"
    assert request["requires_companion_confirmation"] is True


def test_android_registry_rejects_unlisted_packages():
    registry = AndroidAppRegistry(["com.android.settings"])
    with pytest.raises(KeyError):
        registry.prepare_launch("com.example.other")


def test_android_registry_rejects_invalid_package_names():
    with pytest.raises(ValueError):
        AndroidAppRegistry(["not a package"])


def test_android_launch_endpoint_requires_confirmation_and_allowlist(monkeypatch):
    from jarvis.api import server
    monkeypatch.setattr(server, "android_apps", AndroidAppRegistry(["com.android.settings"]))
    client = TestClient(server.app, headers={"Authorization": "Bearer test-token"})
    denied = client.post("/android/launch/prepare", json={"package_name": "com.android.settings"})
    assert denied.status_code == 403
    allowed = client.post("/android/launch/prepare", json={
        "package_name": "com.android.settings", "confirmed": True
    })
    assert allowed.status_code == 200
    assert allowed.json()["status"] == "prepared_not_executed"

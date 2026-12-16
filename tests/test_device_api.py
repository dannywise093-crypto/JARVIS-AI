from fastapi.testclient import TestClient

from jarvis.api.server import app, devices, pairing

client = TestClient(app, headers={
    "Authorization": "Bearer test-token",
    "X-Jarvis-Owner-Token": "test-owner-token",
})


def test_device_heartbeat_requires_valid_token():
    response = client.post("/devices/not-paired/heartbeat",
                           headers={"X-Jarvis-Device-Token": "invalid"})
    assert response.status_code == 401


def test_pairing_api_and_authenticated_heartbeat():
    device_id = "test-android-device"
    requested = client.post("/pairing/request", json={
        "device_id": device_id,
        "name": "Test Android",
        "platform": "android",
        "adapter": "android-companion",
        "capabilities": ["device.status"],
    })
    assert requested.status_code == 201
    request_data = requested.json()
    assert "verification_code" not in request_data

    owner_review = client.get(f"/pairing/pending/{request_data['request_id']}")
    assert owner_review.status_code == 200
    assert owner_review.json()["device"]["device_id"] == device_id

    approved = client.post("/pairing/approve", json={
        "request_id": request_data["request_id"],
        "verification_code": owner_review.json()["verification_code"],
    })
    assert approved.status_code == 200
    token = approved.json()["device_access_token"]

    heartbeat = client.post(
        f"/devices/{device_id}/heartbeat",
        headers={"X-Jarvis-Device-Token": token},
    )
    assert heartbeat.status_code == 200
    assert heartbeat.json()["last_seen"] is not None

    # A wrong token must not update device status.
    denied = client.post(
        f"/devices/{device_id}/heartbeat",
        headers={"X-Jarvis-Device-Token": "incorrect"},
    )
    assert denied.status_code == 401


def test_pairing_review_requires_separate_owner_credential():
    from jarvis.api.server import app
    ownerless_client = TestClient(app, headers={"Authorization": "Bearer test-token"})
    requested = ownerless_client.post("/pairing/request", json={
        "device_id": "test-owner-gate",
        "name": "Owner Gate Test",
        "platform": "linux",
        "adapter": "test-agent",
        "capabilities": ["device.status"],
    })
    assert requested.status_code == 201
    response = ownerless_client.get(f"/pairing/pending/{requested.json()['request_id']}")
    assert response.status_code == 403

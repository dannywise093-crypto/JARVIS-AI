def test_system_awareness_endpoint_is_read_only_and_structured():
    from fastapi.testclient import TestClient
    from jarvis.api.server import app

    response = TestClient(app, headers={"Authorization": "Bearer test-token"}).get("/system/awareness?task_limit=5")
    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "read_only_observation"
    assert "devices" in payload
    assert "tasks" in payload
    assert "capabilities" in payload
    assert payload["limitations"]

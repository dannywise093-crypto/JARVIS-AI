def test_events_endpoint_returns_event_timeline():
    from fastapi.testclient import TestClient
    from jarvis.api.server import app, event_bus

    event_bus.publish("test.ping", "test", {"safe": True})
    response = TestClient(app, headers={"Authorization": "Bearer test-token"}).get("/events?limit=10")
    assert response.status_code == 200
    events = response.json()["events"]
    assert any(item["event_type"] == "test.ping" for item in events)

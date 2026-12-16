import pytest

from jarvis.brain.intelligence import IntelligenceCore


def test_understands_application_request_and_extracts_target():
    result = IntelligenceCore().understand("Open app Settings")
    assert result["intent"]["category"] == "application_control"
    assert result["intent"]["entities"]["application"] == "Settings"
    assert result["execution"] == "not_started"


def test_sensitive_request_stays_confirmation_gated():
    result = IntelligenceCore().understand("Send message to Alex")
    assert result["intent"]["category"] == "sensitive_operation"
    assert any(step["requires_confirmation"] for step in result["plan"]["steps"])


def test_ambiguous_request_requests_clarification():
    result = IntelligenceCore().understand("Do the thing")
    assert result["intent"]["requires_clarification"] is True


def test_context_is_bounded_and_does_not_execute():
    core = IntelligenceCore(context_limit=2)
    for text in ("Check status", "Open app Settings", "Hello JARVIS"):
        result = core.understand(text)
    assert result["context"]["recent_user_turns"] == 2
    assert len(core.context()) == 2
    assert result["execution"] == "not_started"


def test_rejects_empty_instruction():
    with pytest.raises(ValueError):
        IntelligenceCore().understand("  ")


def test_intelligence_http_endpoint_returns_plan():
    from fastapi.testclient import TestClient
    from jarvis.api.server import app

    response = TestClient(app, headers={"Authorization": "Bearer test-token"}).post(
        "/intelligence/understand", json={"message": "Check system status"}
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["intent"]["category"] == "system_status"
    assert payload["decision"]["route"] == "read_only_candidate"
    assert payload["decision"]["execution_allowed"] is False
    assert payload["execution"] == "not_started"

 
def test_intelligence_reports_unavailable_app_control():
    result = IntelligenceCore().understand("Open app Settings")
    assert result["decision"]["route"] == "capability_unavailable"
    assert "device.apps.open" in result["decision"]["unsupported_capabilities"]

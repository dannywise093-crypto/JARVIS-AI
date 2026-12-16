import pytest
from fastapi.testclient import TestClient

from jarvis.automation.executor import CapabilityRegistry
from jarvis.brain.engine import ConversationEngine
from jarvis.brain.planner import TaskPlanner
from jarvis.memory.task_store import TaskStore
from jarvis.security.permissions import is_action_allowed


def test_greeting_addresses_danny():
    assert "Danny" in ConversationEngine().respond("Hello JARVIS")


def test_unknown_actions_are_denied():
    assert is_action_allowed("run_arbitrary_command") is False


def test_sensitive_actions_need_confirmation():
    assert is_action_allowed("delete_file") is False
    assert is_action_allowed("delete_file", confirmed=True) is True


def test_namespaced_capability_policy():
    assert is_action_allowed("system.status") is True
    assert is_action_allowed("device.apps.open") is False
    assert is_action_allowed("device.apps.open", confirmed=True) is True


def test_planner_returns_inspectable_plan_without_execution():
    plan = TaskPlanner().plan("open app settings")
    assert plan.status == "planned_not_executed"
    assert [step.capability for step in plan.steps][-1] == "device.apps.open"


def test_sensitive_plan_requires_review_and_confirmation():
    plan = TaskPlanner().plan("send message to Alex")
    assert any(step.requires_confirmation for step in plan.steps)


def test_empty_goal_is_rejected():
    with pytest.raises(ValueError):
        TaskPlanner().plan("  ")


def test_capability_registry_requires_explicit_registration():
    registry = CapabilityRegistry()
    with pytest.raises(KeyError):
        registry.execute("system.shell")
    registry.register("system.status", lambda: "online")
    assert registry.execute("system.status").output == "online"


def test_capability_registration_rejects_duplicates():
    registry = CapabilityRegistry()
    registry.register("system.status", lambda: "online")
    with pytest.raises(ValueError):
        registry.register("system.status", lambda: "other")


def test_task_store_persists_lifecycle(tmp_path):
    store = TaskStore(str(tmp_path / "tasks.sqlite3"))
    task = store.create("check status", {"steps": []})
    assert task["status"] == "planned"
    updated = store.set_status(task["id"], "completed", {"ok": True})
    assert updated["status"] == "completed"
    assert updated["result"] == {"ok": True}


def test_status_action_endpoint_is_live():
    from jarvis.api.server import app
    client = TestClient(app, headers={"Authorization": "Bearer test-token"})
    response = client.post("/actions/system.status", json={})
    assert response.status_code == 200
    assert response.json()["status"] == "completed"


def test_unregistered_action_endpoint_is_blocked():
    from jarvis.api.server import app
    client = TestClient(app, headers={"Authorization": "Bearer test-token"})
    response = client.post("/actions/system.shell", json={})
    assert response.status_code == 403

from jarvis.brain.engine import ConversationEngine
from jarvis.brain.planner import TaskPlanner
from jarvis.security.permissions import is_action_allowed


def test_greeting_addresses_danny():
    assert "Danny" in ConversationEngine().respond("Hello JARVIS")


def test_unknown_actions_are_denied():
    assert is_action_allowed("run_arbitrary_command") is False


def test_sensitive_actions_need_confirmation():
    assert is_action_allowed("delete_file") is False
    assert is_action_allowed("delete_file", confirmed=True) is True


def test_planner_returns_inspectable_plan_without_execution():
    plan = TaskPlanner().plan("open app settings")
    assert plan.status == "planned_not_executed"
    assert [step.capability for step in plan.steps][-1] == "device.apps.open"


def test_sensitive_plan_requires_review_and_confirmation():
    plan = TaskPlanner().plan("send message to Alex")
    assert any(step.requires_confirmation for step in plan.steps)


def test_empty_goal_is_rejected():
    try:
        TaskPlanner().plan("  ")
    except ValueError:
        return
    raise AssertionError("Expected empty goal to be rejected")

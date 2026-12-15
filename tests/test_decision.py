from jarvis.brain.decision import DecisionEngine


def test_decision_marks_uninstalled_capabilities_unavailable():
    decision = DecisionEngine({"system.status"}).evaluate(
        {"category": "application_control", "requires_clarification": False},
        {"steps": [{"capability": "device.apps.open"}]},
    )
    assert decision.route == "capability_unavailable"
    assert decision.unsupported_capabilities == ("device.apps.open",)
    assert decision.execution_allowed is False


def test_decision_routes_sensitive_action_to_approval():
    decision = DecisionEngine({"task.prepare", "user.review"}).evaluate(
        {"category": "sensitive_operation", "requires_clarification": False},
        {"steps": [
            {"capability": "task.prepare"},
            {"capability": "user.review", "requires_confirmation": True},
        ]},
    )
    assert decision.route == "approval_required"
    assert decision.requires_user_approval is True
    assert decision.execution_allowed is False


def test_decision_requests_clarification_before_capability_checks():
    decision = DecisionEngine().evaluate(
        {"category": "general_task", "requires_clarification": True},
        {"steps": [{"capability": "unknown.action"}]},
    )
    assert decision.route == "clarify"


def test_installed_read_only_plan_is_only_a_candidate():
    decision = DecisionEngine({"system.status"}).evaluate(
        {"category": "system_status", "requires_clarification": False},
        {"steps": [{"capability": "system.status"}]},
    )
    assert decision.route == "read_only_candidate"
    assert decision.execution_allowed is False

import pytest

from jarvis.agent.runtime import AgentRuntime, Capability, CapabilityRegistry


def make_agent():
    registry = CapabilityRegistry()
    registry.register(Capability(
        name="device.status",
        description="Return a safe status summary",
        handler=lambda arguments: {"state": "ready"},
        requires_confirmation=False,
    ))
    registry.register(Capability(
        name="apps.launch",
        description="Launch an app selected by the user",
        handler=lambda arguments: {"package": arguments["package"]},
        requires_confirmation=True,
    ))
    return AgentRuntime("phone-001", registry)


def test_agent_reports_only_installed_capabilities():
    description = make_agent().describe()
    assert description["device_id"] == "phone-001"
    assert [item["name"] for item in description["capabilities"]] == [
        "apps.launch", "device.status"
    ]
    assert description["execution_boundary"] == "installed_capabilities_only"


def test_safe_read_capability_can_run_without_confirmation():
    agent = make_agent()
    result = agent.handle_request({
        "device_id": "phone-001",
        "message_id": "request-001",
        "capability": "device.status",
        "arguments": {},
    })
    assert result["status"] == "completed"
    assert result["output"] == {"state": "ready"}


def test_sensitive_capability_requires_local_confirmation():
    agent = make_agent()
    request = {
        "device_id": "phone-001",
        "capability": "apps.launch",
        "arguments": {"package": "com.example.app"},
    }
    with pytest.raises(PermissionError):
        agent.handle_request(request)
    assert agent.handle_request(request, locally_confirmed=True)["status"] == "completed"


def test_agent_rejects_requests_for_another_device():
    with pytest.raises(PermissionError):
        make_agent().handle_request({
            "device_id": "other-device",
            "capability": "device.status",
            "arguments": {},
        })


def test_agent_never_executes_uninstalled_capabilities():
    with pytest.raises(KeyError):
        make_agent().handle_request({
            "device_id": "phone-001",
            "capability": "system.shell",
            "arguments": {"command": "anything"},
        })


def test_registry_rejects_duplicate_and_invalid_capabilities():
    registry = CapabilityRegistry()
    item = Capability("device.status", lambda arguments: "ok", "status")
    registry.register(item)
    with pytest.raises(ValueError):
        registry.register(item)
    with pytest.raises(ValueError):
        registry.register(Capability("not-namespaced", lambda arguments: None, "bad"))

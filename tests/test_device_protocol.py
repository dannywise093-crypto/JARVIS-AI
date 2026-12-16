import pytest

from jarvis.devices.protocol import (
    AgentIdentity, AgentMessage, CapabilityDescriptor, OperationResult,
    PROTOCOL_VERSION,
)


def test_agent_message_accepts_supported_version_and_namespaced_capability():
    message = AgentMessage(
        message_id="req-001",
        message_type="operation.request",
        device_id="linux-host-01",
        capability="system.status",
        payload={"detail": "summary"},
    )
    message.validate()
    assert message.protocol_version == PROTOCOL_VERSION


@pytest.mark.parametrize("changes", [
    {"message_id": ""},
    {"device_id": ""},
    {"protocol_version": "99.0"},
    {"message_type": "shell.execute"},
    {"capability": "unscoped"},
])
def test_agent_message_rejects_invalid_envelopes(changes):
    values = dict(
        message_id="req-002",
        message_type="heartbeat",
        device_id="windows-host-01",
    )
    values.update(changes)
    with pytest.raises(ValueError):
        AgentMessage(**values).validate()


def test_agent_message_rejects_oversized_payload():
    message = AgentMessage(
        message_id="req-003",
        message_type="event.report",
        device_id="ios-device-01",
        payload={"data": "x" * (65 * 1024)},
    )
    with pytest.raises(ValueError):
        message.validate()


def test_protocol_data_types_are_constructible():
    identity = AgentIdentity("mac-device-01", "macos", "0.1.0")
    capability = CapabilityDescriptor("system.status", "Read basic status")
    result = OperationResult("req-004", True, "completed")
    assert identity.protocol_version == PROTOCOL_VERSION
    assert capability.requires_confirmation is True
    assert result.accepted is True

"""Versioned, transport-neutral contract for authenticated JARVIS device agents.

This module defines message shapes only. It does not open sockets, execute
commands, or grant capabilities; adapters must enforce local OS permissions.
"""
from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

PROTOCOL_VERSION = "1.0"
MAX_PAYLOAD_BYTES = 64 * 1024


@dataclass(frozen=True)
class AgentIdentity:
    device_id: str
    platform: str
    agent_version: str
    protocol_version: str = PROTOCOL_VERSION


@dataclass(frozen=True)
class AgentMessage:
    message_id: str
    message_type: str
    device_id: str
    protocol_version: str = PROTOCOL_VERSION
    capability: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if not self.message_id or len(self.message_id) > 128:
            raise ValueError("Invalid message identifier")
        if not self.device_id or len(self.device_id) > 128:
            raise ValueError("Invalid device identifier")
        if self.protocol_version != PROTOCOL_VERSION:
            raise ValueError("Unsupported protocol version")
        if self.message_type not in {"hello", "heartbeat", "capability.report",
                                     "operation.request", "operation.result",
                                     "event.report"}:
            raise ValueError("Unsupported message type")
        if self.capability is not None and (
            len(self.capability) > 100 or "." not in self.capability
        ):
            raise ValueError("Invalid capability identifier")
        if len(repr(self.payload).encode("utf-8")) > MAX_PAYLOAD_BYTES:
            raise ValueError("Message payload exceeds size limit")


@dataclass(frozen=True)
class CapabilityDescriptor:
    name: str
    description: str
    requires_confirmation: bool = True


@dataclass(frozen=True)
class OperationResult:
    message_id: str
    accepted: bool
    status: str
    result: dict[str, Any] = field(default_factory=dict)
    error_code: str | None = None


@runtime_checkable
class DeviceAgent(Protocol):
    """Interface implemented by a separately installed platform agent."""

    def identity(self) -> AgentIdentity: ...
    def capabilities(self) -> tuple[CapabilityDescriptor, ...]: ...
    async def handle(self, message: AgentMessage) -> OperationResult: ...

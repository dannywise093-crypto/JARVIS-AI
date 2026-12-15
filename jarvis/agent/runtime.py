"""Least-privilege device agent runtime.

The runtime executes only capabilities explicitly installed by a platform
adapter. It intentionally provides no shell, arbitrary-code, or filesystem-wide
execution facility. Platform adapters must enforce OS permissions themselves.
"""
from dataclasses import dataclass
import re
from typing import Callable

_CAPABILITY = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")


@dataclass(frozen=True)
class Capability:
    name: str
    handler: Callable[[dict], object]
    description: str
    requires_confirmation: bool = True


class CapabilityRegistry:
    """Allowlist of concrete operations implemented by this device agent."""

    def __init__(self) -> None:
        self._capabilities: dict[str, Capability] = {}

    def register(self, capability: Capability) -> None:
        if not _CAPABILITY.fullmatch(capability.name):
            raise ValueError("Capability must be a namespaced identifier")
        if not callable(capability.handler):
            raise TypeError("Capability handler must be callable")
        if capability.name in self._capabilities:
            raise ValueError("Capability is already registered")
        self._capabilities[capability.name] = capability

    def inventory(self) -> list[dict]:
        return [
            {"name": item.name, "description": item.description,
             "requires_confirmation": item.requires_confirmation}
            for item in sorted(self._capabilities.values(), key=lambda value: value.name)
        ]

    def execute(self, name: str, arguments: dict, *, confirmed: bool = False) -> dict:
        capability = self._capabilities.get(name)
        if capability is None:
            raise KeyError("Capability is not installed on this device")
        if not isinstance(arguments, dict):
            raise TypeError("Capability arguments must be an object")
        if capability.requires_confirmation and not confirmed:
            raise PermissionError("This operation requires explicit user confirmation")
        # Pass a copy so handlers cannot mutate the caller's request.
        output = capability.handler(dict(arguments))
        return {"capability": name, "status": "completed", "output": output}


class AgentRuntime:
    """Validates controller requests before dispatching to local adapters."""

    def __init__(self, device_id: str, capabilities: CapabilityRegistry) -> None:
        if not isinstance(device_id, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9._:-]{2,127}", device_id
        ):
            raise ValueError("Invalid device identifier")
        self.device_id = device_id
        self.capabilities = capabilities

    def describe(self) -> dict:
        return {
            "device_id": self.device_id,
            "agent_status": "ready",
            "capabilities": self.capabilities.inventory(),
            "execution_boundary": "installed_capabilities_only",
        }

    def handle_request(self, request: dict, *, locally_confirmed: bool = False) -> dict:
        if not isinstance(request, dict):
            raise TypeError("Request must be an object")
        if request.get("device_id") != self.device_id:
            raise PermissionError("Request targets a different device")
        capability = request.get("capability")
        arguments = request.get("arguments", {})
        if not isinstance(capability, str):
            raise ValueError("A capability name is required")
        result = self.capabilities.execute(
            capability, arguments, confirmed=locally_confirmed
        )
        return {
            "device_id": self.device_id,
            "request_id": request.get("message_id"),
            **result,
        }

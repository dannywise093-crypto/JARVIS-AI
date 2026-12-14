"""Capability execution boundary.

Only explicitly registered adapters can run. No shell or arbitrary code execution.
"""
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class ExecutionResult:
    capability: str
    status: str
    output: str


class CapabilityRegistry:
    def __init__(self) -> None:
        self._handlers: dict[str, Callable[[], str]] = {}

    def register(self, capability: str, handler: Callable[[], str]) -> None:
        if not capability or "." not in capability or capability in self._handlers:
            raise ValueError("Capability must be unique and use a namespaced identifier")
        self._handlers[capability] = handler

    def available(self) -> list[str]:
        return sorted(self._handlers)

    def execute(self, capability: str) -> ExecutionResult:
        handler = self._handlers.get(capability)
        if handler is None:
            raise KeyError(f"Capability is not installed: {capability}")
        output = handler()
        return ExecutionResult(capability, "completed", str(output))

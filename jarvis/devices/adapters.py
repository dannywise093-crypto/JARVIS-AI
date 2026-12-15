"""Interfaces implemented by platform-specific, authenticated device adapters."""
from typing import Protocol, runtime_checkable


@runtime_checkable
class DeviceAdapter(Protocol):
    platform: str
    adapter_id: str

    def connect(self, device_id: str) -> dict:
        """Establish an authenticated session with one paired device."""
        ...

    def disconnect(self, device_id: str) -> None:
        """Close an adapter session cleanly."""
        ...

    def status(self, device_id: str) -> dict:
        """Return a limited, user-visible status snapshot."""
        ...

    def invoke(self, device_id: str, capability: str, arguments: dict) -> dict:
        """Invoke one explicitly implemented capability, never arbitrary code."""
        ...

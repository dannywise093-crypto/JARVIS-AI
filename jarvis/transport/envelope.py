"""Validated, platform-neutral messages exchanged with device adapters."""
from dataclasses import dataclass
from datetime import datetime, timezone
import re
import secrets

_TOKEN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{2,127}$")
_CAPABILITY = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")


@dataclass(frozen=True)
class MessageEnvelope:
    message_id: str
    device_id: str
    capability: str
    issued_at: str
    nonce: str
    arguments: dict

    @classmethod
    def create(cls, device_id: str, capability: str, arguments: dict):
        if not _TOKEN.fullmatch(device_id):
            raise ValueError("Invalid device identifier")
        if not _CAPABILITY.fullmatch(capability):
            raise ValueError("Capability must be a namespaced identifier")
        if not isinstance(arguments, dict):
            raise TypeError("Arguments must be a dictionary")
        return cls(
            message_id=secrets.token_urlsafe(18),
            device_id=device_id,
            capability=capability,
            issued_at=datetime.now(timezone.utc).isoformat(),
            nonce=secrets.token_urlsafe(24),
            arguments=dict(arguments),
        )

    def to_dict(self) -> dict:
        return {
            "message_id": self.message_id,
            "device_id": self.device_id,
            "capability": self.capability,
            "issued_at": self.issued_at,
            "nonce": self.nonce,
            "arguments": self.arguments,
        }

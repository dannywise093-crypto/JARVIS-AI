"""Typed identities and connection states for managed devices."""
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True)
class DeviceRecord:
    device_id: str
    name: str
    platform: str
    adapter: str
    paired: bool
    capabilities: tuple[str, ...] = field(default_factory=tuple)
    last_seen: str | None = None

    def to_dict(self) -> dict:
        return {
            "device_id": self.device_id,
            "name": self.name,
            "platform": self.platform,
            "adapter": self.adapter,
            "paired": self.paired,
            "capabilities": list(self.capabilities),
            "last_seen": self.last_seen,
        }


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()

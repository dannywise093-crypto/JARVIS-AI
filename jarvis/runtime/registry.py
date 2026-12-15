"""Registry of installed platform adapters; declarations never imply availability."""
from dataclasses import dataclass
from threading import RLock
from typing import Protocol


SUPPORTED_PLATFORMS = ("android", "ios", "windows", "linux", "macos", "server", "iot", "network")


class RuntimeAdapter(Protocol):
    platform: str
    adapter_id: str

    def connect(self, device_id: str) -> dict: ...
    def disconnect(self, device_id: str) -> None: ...
    def status(self, device_id: str) -> dict: ...
    def invoke(self, device_id: str, capability: str, arguments: dict) -> dict: ...


@dataclass(frozen=True)
class RuntimeDescriptor:
    platform: str
    adapter_id: str
    installed: bool
    capabilities: tuple[str, ...]


class RuntimeRegistry:
    """Tracks actual installed adapters independently of supported target platforms."""

    def __init__(self) -> None:
        self._adapters: dict[str, RuntimeAdapter] = {}
        self._lock = RLock()

    def register(self, adapter: RuntimeAdapter) -> None:
        platform = getattr(adapter, "platform", "")
        adapter_id = getattr(adapter, "adapter_id", "")
        if platform not in SUPPORTED_PLATFORMS:
            raise ValueError("Unsupported runtime platform")
        if not adapter_id:
            raise ValueError("Adapter ID is required")
        with self._lock:
            if platform in self._adapters:
                raise ValueError(f"An adapter is already registered for {platform}")
            self._adapters[platform] = adapter

    def get(self, platform: str) -> RuntimeAdapter | None:
        with self._lock:
            return self._adapters.get(platform)

    def inventory(self) -> list[dict]:
        with self._lock:
            installed = dict(self._adapters)
        return [
            {
                "platform": platform,
                "installed": platform in installed,
                "adapter_id": getattr(installed.get(platform), "adapter_id", None),
                "capabilities": sorted(getattr(installed.get(platform), "capabilities", ())),
            }
            for platform in SUPPORTED_PLATFORMS
        ]

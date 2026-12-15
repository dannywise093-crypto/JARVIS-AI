"""Transport provider registry; only installed transports are advertised."""
from threading import RLock
from typing import Protocol


class Transport(Protocol):
    transport_id: str
    def send(self, device_id: str, message: dict) -> dict: ...


class TransportRegistry:
    def __init__(self):
        self._providers = {}
        self._lock = RLock()

    def register(self, transport: Transport):
        transport_id = getattr(transport, "transport_id", "")
        if not transport_id:
            raise ValueError("Transport ID is required")
        with self._lock:
            if transport_id in self._providers:
                raise ValueError("Transport is already registered")
            self._providers[transport_id] = transport

    def get(self, transport_id: str):
        with self._lock:
            return self._providers.get(transport_id)

    def inventory(self) -> list[dict]:
        with self._lock:
            return [{"transport_id": key, "installed": True}
                    for key in sorted(self._providers)]

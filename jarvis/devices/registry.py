"""Central inventory for explicitly paired devices.

This registry does not scan networks or connect to devices by itself. Concrete,
authenticated adapters will be responsible for transport and operations.
"""
import re
from threading import RLock
from dataclasses import replace

from jarvis.devices.models import utc_now

from jarvis.devices.models import DeviceRecord

_DEVICE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{2,127}$")
_ALLOWED_PLATFORMS = {"android", "windows", "linux", "macos", "iot", "server", "other"}


class DeviceRegistry:
    def __init__(self) -> None:
        self._devices: dict[str, DeviceRecord] = {}
        self._lock = RLock()

    def register_paired(self, device: DeviceRecord) -> DeviceRecord:
        if not _DEVICE_ID.fullmatch(device.device_id):
            raise ValueError("Invalid device identifier")
        if not device.name.strip():
            raise ValueError("Device name is required")
        if device.platform not in _ALLOWED_PLATFORMS:
            raise ValueError("Unsupported device platform")
        if not device.paired:
            raise PermissionError("Only explicitly paired devices can be registered")
        if any(not cap or "." not in cap for cap in device.capabilities):
            raise ValueError("Capabilities must use namespaced identifiers")
        with self._lock:
            if device.device_id in self._devices:
                raise ValueError("Device is already registered")
            self._devices[device.device_id] = device
        return device

    def heartbeat(self, device_id: str) -> dict:
        with self._lock:
            device = self._devices.get(device_id)
            if device is None:
                raise KeyError(f"Unknown device: {device_id}")
            updated = replace(device, last_seen=utc_now())
            self._devices[device_id] = updated
            return updated.to_dict()

    def list_devices(self) -> list[dict]:
        with self._lock:
            return [self._devices[key].to_dict() for key in sorted(self._devices)]

    def get(self, device_id: str) -> dict | None:
        with self._lock:
            device = self._devices.get(device_id)
            return device.to_dict() if device else None

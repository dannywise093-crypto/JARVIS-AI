"""Short-lived, owner-approved pairing sessions for local device enrollment."""
import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass

from jarvis.devices.models import DeviceRecord
from jarvis.devices.registry import DeviceRegistry


@dataclass
class PendingPairing:
    device: DeviceRecord
    code_hash: str
    expires_at: float
    failed_attempts: int = 0
    verification_code: str = ""


class PairingManager:
    def __init__(self, registry: DeviceRegistry, ttl_seconds: int = 300,
                 max_attempts: int = 5) -> None:
        self.registry = registry
        self.ttl_seconds = ttl_seconds
        self.max_attempts = max_attempts
        self._pending: dict[str, PendingPairing] = {}

    @staticmethod
    def _hash(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def request(self, device: DeviceRecord) -> dict:
        request_id = secrets.token_urlsafe(18)
        code = f"{secrets.randbelow(1_000_000):06d}"
        self._pending[request_id] = PendingPairing(
            device=DeviceRecord(
                device_id=device.device_id, name=device.name,
                platform=device.platform, adapter=device.adapter,
                paired=False, capabilities=device.capabilities,
            ),
            code_hash=self._hash(code),
            expires_at=time.monotonic() + self.ttl_seconds,
            verification_code=code,
        )
        return {"request_id": request_id,
                "expires_in_seconds": self.ttl_seconds,
                "instruction": "The trusted owner must review and approve this request."}

    def owner_details(self, request_id: str) -> dict:
        """Return the verification challenge only to the owner-authenticated API."""
        pending = self._pending.get(request_id)
        if pending is None or time.monotonic() > pending.expires_at:
            self._pending.pop(request_id, None)
            raise ValueError("Pairing request is missing or expired")
        return {
            "request_id": request_id,
            "device": {
                "device_id": pending.device.device_id,
                "name": pending.device.name,
                "platform": pending.device.platform,
                "adapter": pending.device.adapter,
                "capabilities": list(pending.device.capabilities),
            },
            "verification_code": pending.verification_code,
            "expires_in_seconds": max(0, int(pending.expires_at - time.monotonic())),
        }

    def approve(self, request_id: str, verification_code: str) -> dict:
        pending = self._pending.get(request_id)
        if pending is None or time.monotonic() > pending.expires_at:
            self._pending.pop(request_id, None)
            raise ValueError("Pairing request is missing or expired")
        if not hmac.compare_digest(pending.code_hash, self._hash(verification_code)):
            pending.failed_attempts += 1
            if pending.failed_attempts >= self.max_attempts:
                self._pending.pop(request_id, None)
            raise PermissionError("Verification code is incorrect")
        self._pending.pop(request_id, None)
        paired = DeviceRecord(
            device_id=pending.device.device_id, name=pending.device.name,
            platform=pending.device.platform, adapter=pending.device.adapter,
            paired=True, capabilities=pending.device.capabilities,
        )
        self.registry.register_paired(paired)
        token = secrets.token_urlsafe(32)
        self.registry.store_token_hash(paired.device_id, self._hash(token))
        return {"device": paired.to_dict(), "device_access_token": token,
                "token_notice": "Store this token securely. It is shown only once."}

    def revoke(self, device_id: str) -> bool:
        """Revoke device credentials and remove its paired-device record."""
        return self.registry.remove(device_id)

    def authenticate(self, device_id: str, token: str) -> bool:
        expected = self.registry.get_token_hash(device_id)
        if expected is None:
            return False
        return hmac.compare_digest(expected, self._hash(token))

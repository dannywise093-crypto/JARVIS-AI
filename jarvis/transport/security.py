"""Message authentication and replay protection primitives.

Keys must be generated and stored by a platform keystore or secret manager in
production. This module deliberately does not persist or export device keys.
"""
import hashlib
import hmac
import json
import time
from datetime import datetime
from threading import RLock


class MessageAuthenticator:
    """Authenticate canonical messages and reject stale or replayed requests.

    Replay state is process-local. A production multi-instance deployment must
    use a shared, atomic replay store and rotate per-device keys.
    """

    def __init__(self, *, max_age_seconds: int = 60, max_entries: int = 10000):
        if max_age_seconds < 1 or max_entries < 1:
            raise ValueError("Limits must be positive")
        self.max_age_seconds = max_age_seconds
        self.max_entries = max_entries
        self._seen: dict[str, float] = {}
        self._lock = RLock()

    @staticmethod
    def _canonical(message: dict) -> bytes:
        if not isinstance(message, dict):
            raise TypeError("Message must be an object")
        return json.dumps(
            message, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")

    @staticmethod
    def _valid_key(key: bytes) -> None:
        if not isinstance(key, bytes) or len(key) < 32:
            raise ValueError("Authentication key must contain at least 32 bytes")

    def sign(self, message: dict, key: bytes) -> str:
        self._valid_key(key)
        return hmac.new(key, self._canonical(message), hashlib.sha256).hexdigest()

    def verify(
        self, message: dict, signature: str, key: bytes, *, now: float | None = None
    ) -> bool:
        self._valid_key(key)
        if not isinstance(message, dict) or not isinstance(signature, str):
            return False
        expected = self.sign(message, key)
        if not hmac.compare_digest(expected, signature):
            return False

        try:
            issued_text = message["issued_at"]
            nonce = message["nonce"]
            message_id = message["message_id"]
            device_id = message["device_id"]
            if not all(isinstance(value, str) and value for value in
                       (issued_text, nonce, message_id, device_id)):
                return False
            issued_dt = datetime.fromisoformat(issued_text.replace("Z", "+00:00"))
            if issued_dt.tzinfo is None or issued_dt.utcoffset() is None:
                return False
            issued = issued_dt.timestamp()
        except (KeyError, TypeError, ValueError, OverflowError):
            return False

        current = time.time() if now is None else now
        if abs(current - issued) > self.max_age_seconds:
            return False

        replay_key = f"{device_id}:{nonce}"
        with self._lock:
            self._seen = {
                item: expiry for item, expiry in self._seen.items()
                if expiry >= current
            }
            if replay_key in self._seen or len(self._seen) >= self.max_entries:
                return False
            self._seen[replay_key] = issued + self.max_age_seconds
        return True

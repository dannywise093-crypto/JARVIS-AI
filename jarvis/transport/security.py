"""Message authentication and replay protection primitives.

Keys must be generated and stored by a platform keystore or secret manager in
production. This module deliberately does not persist or export device keys.
"""
import hashlib
import hmac
import json
import time
from threading import RLock


class MessageAuthenticator:
    def __init__(self, *, max_age_seconds: int = 60, max_entries: int = 10000):
        if max_age_seconds < 1 or max_entries < 1:
            raise ValueError("Limits must be positive")
        self.max_age_seconds = max_age_seconds
        self.max_entries = max_entries
        self._seen: dict[str, float] = {}
        self._lock = RLock()

    @staticmethod
    def _canonical(message: dict) -> bytes:
        return json.dumps(message, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=False).encode("utf-8")

    def sign(self, message: dict, key: bytes) -> str:
        if not isinstance(key, bytes) or len(key) < 32:
            raise ValueError("Authentication key must contain at least 32 bytes")
        return hmac.new(key, self._canonical(message), hashlib.sha256).hexdigest()

    def verify(self, message: dict, signature: str, key: bytes,
               *, now: float | None = None) -> bool:
        expected = self.sign(message, key)
        if not isinstance(signature, str) or not hmac.compare_digest(expected, signature):
            return False
        try:
            issued = __import__("datetime").datetime.fromisoformat(message["issued_at"]).timestamp()
            nonce = message["nonce"]
            message_id = message["message_id"]
        except (KeyError, TypeError, ValueError):
            return False
        current = time.time() if now is None else now
        if abs(current - issued) > self.max_age_seconds or not nonce or not message_id:
            return False
        with self._lock:
            self._seen = {item: expiry for item, expiry in self._seen.items() if expiry >= current}
            replay_key = f"{message['device_id']}:{nonce}"
            if replay_key in self._seen:
                return False
            if len(self._seen) >= self.max_entries:
                return False
            self._seen[replay_key] = issued + self.max_age_seconds
        return True

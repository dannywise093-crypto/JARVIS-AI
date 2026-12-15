"""Platform-neutral voice session lifecycle.

This module defines session policy and state only. Platform adapters supply
microphone capture, speech recognition, speech synthesis and audio playback.
Raw audio and transcripts are deliberately not persisted here.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from uuid import uuid4


@dataclass
class VoiceSession:
    session_id: str
    device_id: str
    state: str = "active"
    input_mode: str = "audio"
    output_mode: str = "audio"
    started_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    closed_at: str | None = None

    def describe(self) -> dict:
        return {
            "session_id": self.session_id,
            "device_id": self.device_id,
            "state": self.state,
            "input_mode": self.input_mode,
            "output_mode": self.output_mode,
            "started_at": self.started_at,
            "closed_at": self.closed_at,
            "conversation_mode": "voice_only",
        }


class VoiceSessionManager:
    """Owns active voice sessions without storing audio or transcript content."""

    def __init__(self) -> None:
        self._sessions: dict[str, VoiceSession] = {}
        self._lock = RLock()

    def start(self, device_id: str) -> dict:
        device_id = device_id.strip()
        if len(device_id) < 3 or len(device_id) > 128:
            raise ValueError("A valid paired-device identifier is required")
        with self._lock:
            session = VoiceSession(session_id=str(uuid4()), device_id=device_id)
            self._sessions[session.session_id] = session
            return session.describe()

    def get(self, session_id: str) -> dict | None:
        with self._lock:
            session = self._sessions.get(session_id)
            return session.describe() if session else None

    def pause(self, session_id: str) -> dict:
        with self._lock:
            session = self._require_active(session_id)
            session.state = "paused"
            return session.describe()

    def resume(self, session_id: str) -> dict:
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                raise KeyError("Voice session not found")
            if session.state != "paused":
                raise ValueError("Only a paused voice session can be resumed")
            session.state = "active"
            return session.describe()

    def close(self, session_id: str) -> dict:
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                raise KeyError("Voice session not found")
            if session.state == "closed":
                return session.describe()
            session.state = "closed"
            session.closed_at = datetime.now(timezone.utc).isoformat()
            return session.describe()

    def _require_active(self, session_id: str) -> VoiceSession:
        session = self._sessions.get(session_id)
        if session is None:
            raise KeyError("Voice session not found")
        if session.state != "active":
            raise ValueError("Voice session is not active")
        return session

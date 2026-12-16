"""Adapter-driven audio conversation pipeline.

Native platform hosts provide microphone capture and audio playback. Speech
adapters implement recognition and synthesis. This module never stores audio
or transcripts and does not expose a text-chat endpoint.
"""
from dataclasses import dataclass
from typing import Callable, Protocol

from jarvis.voice.session import VoiceSessionManager

MAX_AUDIO_BYTES = 8 * 1024 * 1024
SUPPORTED_AUDIO_TYPES = frozenset({"audio/wav", "audio/webm", "audio/ogg", "audio/mpeg", "audio/3gpp"})


class SpeechRecognizer(Protocol):
    def transcribe(self, audio: bytes, content_type: str) -> str: ...


class SpeechSynthesizer(Protocol):
    def synthesize(self, text: str) -> bytes: ...


@dataclass(frozen=True)
class VoiceTurn:
    session_id: str
    audio: bytes
    content_type: str


@dataclass(frozen=True)
class VoiceReply:
    session_id: str
    audio: bytes
    content_type: str = "audio/mpeg"
    conversation_mode: str = "voice_only"


class VoicePipeline:
    """Runs one authorized voice turn from audio input to spoken audio output."""

    def __init__(
        self,
        sessions: VoiceSessionManager,
        recognizer: SpeechRecognizer,
        synthesizer: SpeechSynthesizer,
        respond: Callable[[str], str],
    ) -> None:
        self._sessions = sessions
        self._recognizer = recognizer
        self._synthesizer = synthesizer
        self._respond = respond

    def process(self, turn: VoiceTurn) -> VoiceReply:
        session = self._sessions.get(turn.session_id)
        if session is None:
            raise KeyError("Voice session not found")
        if session["state"] != "active":
            raise ValueError("Voice session is not active")
        if turn.content_type not in SUPPORTED_AUDIO_TYPES:
            raise ValueError("Unsupported audio content type")
        if not isinstance(turn.audio, bytes) or not turn.audio:
            raise ValueError("Audio input must be non-empty bytes")
        if len(turn.audio) > MAX_AUDIO_BYTES:
            raise ValueError("Audio input exceeds the 8 MiB limit")

        # Transcript exists only in this call's memory; it is not returned or saved.
        transcript = self._recognizer.transcribe(turn.audio, turn.content_type).strip()
        if not transcript:
            raise ValueError("Speech recognition returned no speech")
        response_text = self._respond(transcript)
        if not isinstance(response_text, str) or not response_text.strip():
            raise RuntimeError("Conversation engine returned no spoken response")
        spoken_audio = self._synthesizer.synthesize(response_text)
        if not isinstance(spoken_audio, bytes) or not spoken_audio:
            raise RuntimeError("Speech synthesis returned no audio")
        return VoiceReply(session_id=turn.session_id, audio=spoken_audio)

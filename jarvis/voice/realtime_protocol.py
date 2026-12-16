"""Validated event envelopes for the JARVIS streaming voice transport.

Protocol shape is adapted from the MIT-licensed eadmin2/jarvis_ai WebSocket
design, but implemented independently for JARVIS's authenticated API.
No upstream server, HUD, or Hermes execution code is imported.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any

MAX_CONTROL_BYTES = 8_192
MAX_PCM_BYTES = 64_000
SUPPORTED_SAMPLE_RATES = frozenset({16_000, 24_000, 48_000})
CONVERSATION_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,96}$")
RUN_ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")
APPROVAL_ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")


class VoiceProtocolError(ValueError):
    """Raised when a streaming voice message violates the transport contract."""


@dataclass(frozen=True)
class ClientEvent:
    type: str
    sample_rate: int | None = None
    audio_format: str | None = None
    channels: int | None = None
    conversation: str | None = None
    run_id: str | None = None
    approval_id: str | None = None
    decision: str | None = None


def _identifier(value: Any, pattern: re.Pattern[str], field: str) -> str:
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise VoiceProtocolError(f"Invalid {field}")
    return value


def parse_client_event(payload: str | bytes) -> ClientEvent:
    """Parse a bounded JSON control event from an authenticated voice socket."""
    if isinstance(payload, bytes):
        try:
            payload = payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise VoiceProtocolError("Control event must be UTF-8 JSON") from exc
    if not isinstance(payload, str) or len(payload.encode("utf-8")) > MAX_CONTROL_BYTES:
        raise VoiceProtocolError("Control event exceeds size limit")
    try:
        data = json.loads(payload)
    except (TypeError, json.JSONDecodeError) as exc:
        raise VoiceProtocolError("Malformed JSON control event") from exc
    if not isinstance(data, dict):
        raise VoiceProtocolError("Control event must be a JSON object")

    event_type = data.get("type")
    if event_type == "start":
        sample_rate = data.get("sample_rate", 16_000)
        channels = data.get("channels", 1)
        audio_format = data.get("format", "pcm_s16le")
        if sample_rate not in SUPPORTED_SAMPLE_RATES:
            raise VoiceProtocolError("Unsupported audio sample rate")
        if channels != 1 or audio_format != "pcm_s16le":
            raise VoiceProtocolError("Only mono pcm_s16le audio is supported")
        conversation = data.get("conversation", "default")
        return ClientEvent(
            type="start", sample_rate=sample_rate, channels=1,
            audio_format=audio_format,
            conversation=_identifier(conversation, CONVERSATION_RE, "conversation"),
        )
    if event_type in {"stop", "stop_run"}:
        run_id = data.get("run_id")
        if run_id is not None:
            run_id = _identifier(run_id, RUN_ID_RE, "run_id")
        return ClientEvent(type=event_type, run_id=run_id)
    if event_type == "approval_decision":
        decision = data.get("decision")
        if decision not in {"allow", "deny"}:
            raise VoiceProtocolError("Approval decision must be allow or deny")
        return ClientEvent(
            type=event_type,
            run_id=_identifier(data.get("run_id"), RUN_ID_RE, "run_id"),
            approval_id=_identifier(data.get("approval_id"), APPROVAL_ID_RE, "approval_id"),
            decision=decision,
        )
    raise VoiceProtocolError("Unsupported client event type")


def validate_pcm_chunk(payload: bytes) -> bytes:
    """Validate one mono signed-16-bit PCM chunk before it reaches the VAD/STT."""
    if not isinstance(payload, bytes) or not payload:
        raise VoiceProtocolError("Audio chunk must be non-empty binary data")
    if len(payload) > MAX_PCM_BYTES:
        raise VoiceProtocolError("Audio chunk exceeds size limit")
    if len(payload) % 2:
        raise VoiceProtocolError("PCM chunk must contain complete 16-bit samples")
    return payload


def server_event(event_type: str, **fields: Any) -> str:
    """Serialize an allowlisted server event without leaking arbitrary objects."""
    allowed = {
        "status", "transcript", "partial_transcript", "agent_status",
        "run_started", "approval_request", "error", "done",
    }
    if event_type not in allowed:
        raise VoiceProtocolError("Unsupported server event type")
    try:
        return json.dumps({"type": event_type, **fields}, separators=(",", ":"))
    except (TypeError, ValueError) as exc:
        raise VoiceProtocolError("Server event is not JSON serializable") from exc

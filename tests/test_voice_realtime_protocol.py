import json
import pytest

from jarvis.voice.realtime_protocol import (
    VoiceProtocolError, parse_client_event, server_event, validate_pcm_chunk,
)


def test_parse_start_event_defaults_to_mono_pcm():
    event = parse_client_event('{"type":"start"}')
    assert event.type == "start"
    assert event.sample_rate == 16000
    assert event.audio_format == "pcm_s16le"
    assert event.channels == 1


def test_parse_start_rejects_unsupported_audio_settings():
    with pytest.raises(VoiceProtocolError):
        parse_client_event('{"type":"start","sample_rate":44100}')
    with pytest.raises(VoiceProtocolError):
        parse_client_event('{"type":"start","channels":2}')


def test_parse_stop_and_stop_run():
    assert parse_client_event('{"type":"stop"}').type == "stop"
    assert parse_client_event('{"type":"stop_run","run_id":"run-12"}').run_id == "run-12"


def test_approval_decision_requires_scoped_identifiers_and_valid_choice():
    event = parse_client_event(json.dumps({
        "type": "approval_decision", "run_id": "run-1",
        "approval_id": "approval-1", "decision": "deny",
    }))
    assert event.decision == "deny"
    with pytest.raises(VoiceProtocolError):
        parse_client_event('{"type":"approval_decision","run_id":"r","approval_id":"a","decision":"maybe"}')


def test_rejects_unknown_or_oversized_control_events():
    with pytest.raises(VoiceProtocolError):
        parse_client_event('{"type":"execute_shell"}')
    with pytest.raises(VoiceProtocolError):
        parse_client_event(" " * 8193)


def test_pcm_chunk_validation():
    assert validate_pcm_chunk(b"\x00\x00") == b"\x00\x00"
    with pytest.raises(VoiceProtocolError):
        validate_pcm_chunk(b"")
    with pytest.raises(VoiceProtocolError):
        validate_pcm_chunk(b"x")
    with pytest.raises(VoiceProtocolError):
        validate_pcm_chunk(b"x" * 64002)


def test_server_event_is_allowlisted():
    assert json.loads(server_event("done", duration_ms=12))["type"] == "done"
    with pytest.raises(VoiceProtocolError):
        server_event("execute")

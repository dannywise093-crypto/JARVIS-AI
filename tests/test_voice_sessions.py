import pytest

from jarvis.voice.session import VoiceSessionManager


def test_voice_session_is_audio_in_and_audio_out():
    manager = VoiceSessionManager()
    session = manager.start("desktop-001")
    assert session["input_mode"] == "audio"
    assert session["output_mode"] == "audio"
    assert session["conversation_mode"] == "voice_only"
    assert session["state"] == "active"


def test_voice_session_pause_resume_and_close():
    manager = VoiceSessionManager()
    session = manager.start("phone-001")
    paused = manager.pause(session["session_id"])
    assert paused["state"] == "paused"
    resumed = manager.resume(session["session_id"])
    assert resumed["state"] == "active"
    closed = manager.close(session["session_id"])
    assert closed["state"] == "closed"
    assert closed["closed_at"] is not None


def test_voice_session_rejects_invalid_device_identifier():
    with pytest.raises(ValueError):
        VoiceSessionManager().start("x")


def test_closed_voice_session_cannot_resume():
    manager = VoiceSessionManager()
    session = manager.start("desktop-001")
    manager.close(session["session_id"])
    with pytest.raises(ValueError):
        manager.resume(session["session_id"])


def test_pause_requires_active_session():
    manager = VoiceSessionManager()
    session = manager.start("desktop-001")
    manager.pause(session["session_id"])
    with pytest.raises(ValueError):
        manager.pause(session["session_id"])

import pytest

from jarvis.voice.pipeline import VoicePipeline, VoiceTurn
from jarvis.voice.session import VoiceSessionManager


class FakeRecognizer:
    def transcribe(self, audio, content_type):
        assert audio == b"sample-audio"
        assert content_type == "audio/wav"
        return "What is the system status?"


class FakeSynthesizer:
    def synthesize(self, text):
        assert text == "All systems are awaiting connection."
        return b"spoken-audio"


def make_pipeline():
    sessions = VoiceSessionManager()
    session = sessions.start("desktop-001")
    pipeline = VoicePipeline(
        sessions,
        FakeRecognizer(),
        FakeSynthesizer(),
        lambda transcript: "All systems are awaiting connection.",
    )
    return sessions, session, pipeline


def test_voice_pipeline_returns_audio_not_transcript():
    _, session, pipeline = make_pipeline()
    reply = pipeline.process(VoiceTurn(session["session_id"], b"sample-audio", "audio/wav"))
    assert reply.audio == b"spoken-audio"
    assert reply.content_type == "audio/mpeg"
    assert reply.conversation_mode == "voice_only"
    assert not hasattr(reply, "transcript")


def test_voice_pipeline_rejects_unknown_session():
    _, _, pipeline = make_pipeline()
    with pytest.raises(KeyError):
        pipeline.process(VoiceTurn("missing-session", b"sample-audio", "audio/wav"))


def test_voice_pipeline_rejects_paused_session():
    sessions, session, pipeline = make_pipeline()
    sessions.pause(session["session_id"])
    with pytest.raises(ValueError, match="not active"):
        pipeline.process(VoiceTurn(session["session_id"], b"sample-audio", "audio/wav"))


def test_voice_pipeline_rejects_unsupported_audio_type():
    _, session, pipeline = make_pipeline()
    with pytest.raises(ValueError, match="Unsupported"):
        pipeline.process(VoiceTurn(session["session_id"], b"sample-audio", "text/plain"))


def test_voice_pipeline_rejects_empty_and_oversized_audio():
    _, session, pipeline = make_pipeline()
    with pytest.raises(ValueError, match="non-empty"):
        pipeline.process(VoiceTurn(session["session_id"], b"", "audio/wav"))
    with pytest.raises(ValueError, match="8 MiB"):
        pipeline.process(VoiceTurn(session["session_id"], b"x" * (8 * 1024 * 1024 + 1), "audio/wav"))

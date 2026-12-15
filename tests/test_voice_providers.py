import httpx
import pytest

from jarvis.voice.providers import OpenAISpeechProvider, VoiceProviderError


class FakeResponse:
    def __init__(self, *, payload=None, content=b""):
        self._payload = payload or {}
        self.content = content

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


def test_provider_reports_unconfigured_without_credentials():
    provider = OpenAISpeechProvider(api_key="")
    assert provider.configured is False
    with pytest.raises(VoiceProviderError, match="not configured"):
        provider.transcribe(b"audio", "audio/wav")


def test_transcription_sends_audio_and_returns_transcript(monkeypatch):
    captured = {}

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return FakeResponse(payload={"text": "Hello JARVIS"})

    monkeypatch.setattr(httpx, "post", fake_post)
    provider = OpenAISpeechProvider(api_key="test-secret", base_url="https://speech.example/v1")
    assert provider.transcribe(b"wav-data", "audio/wav") == "Hello JARVIS"
    assert captured["url"] == "https://speech.example/v1/audio/transcriptions"
    assert captured["headers"]["Authorization"] == "Bearer test-secret"
    assert captured["data"] == {"model": "whisper-1"}
    assert captured["files"]["file"][0] == "input.wav"


def test_synthesis_returns_audio_and_uses_configured_voice(monkeypatch):
    captured = {}

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return FakeResponse(content=b"mp3-audio")

    monkeypatch.setattr(httpx, "post", fake_post)
    provider = OpenAISpeechProvider(
        api_key="test-secret",
        tts_model="test-tts",
        tts_voice="test-voice",
    )
    assert provider.synthesize("Hello there") == b"mp3-audio"
    assert captured["url"].endswith("/audio/speech")
    assert captured["json"] == {
        "model": "test-tts",
        "voice": "test-voice",
        "input": "Hello there",
        "response_format": "mp3",
    }


def test_provider_converts_http_errors_to_safe_provider_error(monkeypatch):
    def fail(*args, **kwargs):
        raise httpx.ConnectError("private network detail")

    monkeypatch.setattr(httpx, "post", fail)
    provider = OpenAISpeechProvider(api_key="test-secret")
    with pytest.raises(VoiceProviderError, match="Speech recognition provider request failed") as exc:
        provider.transcribe(b"audio", "audio/wav")
    assert "private network detail" not in str(exc.value)


def test_provider_rejects_empty_synthesized_audio(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *args, **kwargs: FakeResponse(content=b""))
    provider = OpenAISpeechProvider(api_key="test-secret")
    with pytest.raises(VoiceProviderError, match="empty audio"):
        provider.synthesize("Hello")

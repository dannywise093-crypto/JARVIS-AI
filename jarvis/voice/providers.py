"""OpenAI-compatible speech provider adapters.

Credentials are read only from environment variables. No key is stored in source
or returned by the API. The base URL can point to a compatible provider or a
self-hosted gateway.
"""
import os
from io import BytesIO

import httpx


class VoiceProviderError(RuntimeError):
    """A speech provider request failed safely."""


class OpenAISpeechProvider:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        stt_model: str | None = None,
        tts_model: str | None = None,
        tts_voice: str | None = None,
        timeout_seconds: float = 45.0,
    ) -> None:
        self.api_key = api_key or os.getenv("JARVIS_VOICE_API_KEY", "")
        self.base_url = (base_url or os.getenv(
            "JARVIS_VOICE_BASE_URL", "https://api.openai.com/v1"
        )).rstrip("/")
        self.stt_model = stt_model or os.getenv("JARVIS_STT_MODEL", "whisper-1")
        self.tts_model = tts_model or os.getenv("JARVIS_TTS_MODEL", "tts-1")
        self.tts_voice = tts_voice or os.getenv("JARVIS_TTS_VOICE", "alloy")
        self.timeout_seconds = timeout_seconds

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def _headers(self) -> dict[str, str]:
        if not self.api_key:
            raise VoiceProviderError("Voice provider is not configured")
        return {"Authorization": f"Bearer {self.api_key}"}

    def transcribe(self, audio: bytes, content_type: str) -> str:
        extension = {
            "audio/wav": "wav",
            "audio/webm": "webm",
            "audio/ogg": "ogg",
            "audio/mpeg": "mp3",
            "audio/3gpp": "3gp",
        }[content_type]
        try:
            response = httpx.post(
                f"{self.base_url}/audio/transcriptions",
                headers=self._headers(),
                data={"model": self.stt_model},
                files={"file": (f"input.{extension}", BytesIO(audio), content_type)},
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            transcript = response.json().get("text", "")
            if not isinstance(transcript, str):
                raise VoiceProviderError("Speech provider returned an invalid transcript")
            return transcript
        except httpx.HTTPError as exc:
            raise VoiceProviderError("Speech recognition provider request failed") from exc

    def synthesize(self, text: str) -> bytes:
        try:
            response = httpx.post(
                f"{self.base_url}/audio/speech",
                headers={**self._headers(), "Content-Type": "application/json"},
                json={
                    "model": self.tts_model,
                    "voice": self.tts_voice,
                    "input": text,
                    "response_format": "mp3",
                },
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            if not response.content:
                raise VoiceProviderError("Speech provider returned empty audio")
            return response.content
        except httpx.HTTPError as exc:
            raise VoiceProviderError("Speech synthesis provider request failed") from exc


class LocalSpeechProvider(OpenAISpeechProvider):
    """No-key adapter for a trusted self-hosted OpenAI-compatible speech server.

    The service must implement /audio/transcriptions and /audio/speech.
    localhost refers to the JARVIS API host/container, not a remote phone.
    """

    def __init__(self) -> None:
        super().__init__(
            api_key="",
            base_url=os.getenv("JARVIS_LOCAL_VOICE_BASE_URL", "http://127.0.0.1:8080/v1"),
            stt_model=os.getenv("JARVIS_LOCAL_STT_MODEL", "whisper-1"),
            tts_model=os.getenv("JARVIS_LOCAL_TTS_MODEL", "tts-1"),
            tts_voice=os.getenv("JARVIS_LOCAL_TTS_VOICE", "alloy"),
        )

    @property
    def configured(self) -> bool:
        return os.getenv("JARVIS_VOICE_PROVIDER", "disabled").strip().casefold() == "local"

    def _headers(self) -> dict[str, str]:
        # No credential is sent to the self-hosted endpoint.
        return {}

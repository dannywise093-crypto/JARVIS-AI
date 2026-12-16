"""Speech provider adapters for JARVIS.

Hosted TTS is opt-in and credentials are read only from environment variables.
"""
import os
from io import BytesIO

import httpx


class VoiceProviderError(RuntimeError):
    """A speech provider request failed safely."""


class OpenAISpeechProvider:
    def __init__(self, api_key=None, base_url=None, stt_model=None, tts_model=None, tts_voice=None, timeout_seconds=45.0):
        self.api_key = api_key or os.getenv("JARVIS_VOICE_API_KEY", "")
        self.base_url = (base_url or os.getenv("JARVIS_VOICE_BASE_URL", "https://api.openai.com/v1")).rstrip("/")
        self.stt_model = stt_model or os.getenv("JARVIS_STT_MODEL", "whisper-1")
        self.tts_model = tts_model or os.getenv("JARVIS_TTS_MODEL", "tts-1")
        self.tts_voice = tts_voice or os.getenv("JARVIS_TTS_VOICE", "alloy")
        self.timeout_seconds = timeout_seconds

    @property
    def configured(self):
        return bool(self.api_key)

    def _headers(self):
        if not self.api_key:
            raise VoiceProviderError("Speech recognition provider is not configured")
        return {"Authorization": f"Bearer {self.api_key}"}

    def transcribe(self, audio, content_type):
        extension = {"audio/wav":"wav","audio/webm":"webm","audio/ogg":"ogg","audio/mpeg":"mp3","audio/3gpp":"3gp"}.get(content_type)
        if not extension:
            raise VoiceProviderError("Unsupported audio format")
        try:
            response = httpx.post(f"{self.base_url}/audio/transcriptions", headers=self._headers(),
                data={"model":self.stt_model}, files={"file":(f"input.{extension}",BytesIO(audio),content_type)}, timeout=self.timeout_seconds)
            response.raise_for_status()
            transcript = response.json().get("text","")
            if not isinstance(transcript,str):
                raise VoiceProviderError("Speech provider returned an invalid transcript")
            return transcript
        except httpx.HTTPError as exc:
            raise VoiceProviderError("Speech recognition provider request failed") from exc


class ElevenLabsSpeechSynthesizer:
    """ElevenLabs Flash TTS; requires a selected voice ID and server-side API key."""
    def __init__(self):
        self.api_key = os.getenv("JARVIS_ELEVENLABS_API_KEY", "")
        self.voice_id = os.getenv("JARVIS_ELEVENLABS_VOICE_ID", "")
        # Let ElevenLabs use its own default TTS engine and saved voice settings.
        # JARVIS selects the voice by voice_id; it does not force a model or override settings.
        self.timeout_seconds = float(os.getenv("JARVIS_ELEVENLABS_TIMEOUT", "45"))

    @property
    def configured(self):
        return bool(self.api_key and self.voice_id)

    def synthesize(self, text):
        if not self.configured:
            raise VoiceProviderError("Configure the ElevenLabs API key and voice ID in the server environment")
        if not isinstance(text,str) or not text.strip() or len(text)>5000:
            raise VoiceProviderError("Speech text is empty or exceeds the 5000-character limit")
        # Preserve J.A.R.V.I.S. in written replies, but pronounce it as one word in audio.
        spoken_text = text.replace("J.A.R.V.I.S.", "Jarvis").replace("J.A.R.V.I.S", "Jarvis")
        try:
            response = httpx.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}",
                headers={"xi-api-key":self.api_key,"Content-Type":"application/json","Accept":"audio/mpeg"},
                # Only send the text. The voice is selected by the voice_id in the URL;
                # model and voice settings are left to ElevenLabs defaults / saved voice config.
                json={"text":spoken_text},
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            if not response.content:
                raise VoiceProviderError("ElevenLabs returned empty audio")
            return response.content
        except httpx.HTTPError as exc:
            raise VoiceProviderError("ElevenLabs speech synthesis request failed") from exc


class LocalSpeechProvider(OpenAISpeechProvider):
    """No-key adapter for a trusted self-hosted OpenAI-compatible speech server."""
    def __init__(self):
        super().__init__(api_key="",
            base_url=os.getenv("JARVIS_LOCAL_VOICE_BASE_URL","http://127.0.0.1:8080/v1"),
            stt_model=os.getenv("JARVIS_LOCAL_STT_MODEL","whisper-1"))
    @property
    def configured(self):
        return os.getenv("JARVIS_VOICE_PROVIDER","disabled").strip().casefold()=="local"
    def _headers(self):
        return {}

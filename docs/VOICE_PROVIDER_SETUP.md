# JARVIS speech provider setup

JARVIS supports two speech-provider modes.

## Local self-hosted mode (no API usage fees)

Set these variables on the JARVIS API host:

- `JARVIS_VOICE_PROVIDER=local`
- `JARVIS_LOCAL_VOICE_BASE_URL=http://127.0.0.1:8080/v1`
- `JARVIS_LOCAL_STT_MODEL=whisper-1`
- `JARVIS_LOCAL_TTS_MODEL=tts-1`
- `JARVIS_LOCAL_TTS_VOICE=alloy`

The endpoint must be a trusted self-hosted service implementing:

- `POST /audio/transcriptions`: multipart audio and model, returning JSON
  with a string `text`.
- `POST /audio/speech`: JSON model, voice, input and response_format,
  returning audio bytes.

The local adapter sends no API key. Do not expose an unauthenticated speech
server to the public internet. Use a private network and TLS if traffic leaves
the host.

**Important:** localhost means the machine/container running the JARVIS API.
When the API runs on Render, localhost is the Render container, not the user's
Android phone. A phone-hosted model cannot be reached through this URL. It
requires a secure reachable endpoint or running the API and speech service
together on the same device/host.

## Hosted mode (may cost money)

The existing OpenAI-compatible hosted provider uses `JARVIS_VOICE_API_KEY`
and the `JARVIS_VOICE_BASE_URL`, `JARVIS_STT_MODEL`, `JARVIS_TTS_MODEL`
and `JARVIS_TTS_VOICE` settings. Leave the key blank and provider disabled
unless hosted usage is intentionally approved.

## Audio pipeline

The API accepts bounded audio clips from authenticated paired devices and
returns audio only. Transcripts and raw audio are not persisted by the voice
pipeline. Continuous streaming, wake-word detection, native microphone and
speaker integration, and interruption handling remain separate development
tasks.

# Configure real JARVIS speech

JARVIS now includes an OpenAI-compatible speech provider adapter. It calls a
configured provider's speech-to-text and text-to-speech endpoints; it does not
contain a bundled speech model and does not ship with credentials.

## Environment configuration

Set these variables in the runtime environment (or a private, untracked .env):

- `JARVIS_VOICE_API_KEY`: provider API key.
- `JARVIS_VOICE_BASE_URL`: API base URL; defaults to
  `https://api.openai.com/v1`.
- `JARVIS_STT_MODEL`: speech recognition model; defaults to `whisper-1`.
- `JARVIS_TTS_MODEL`: speech synthesis model; defaults to `tts-1`.
- `JARVIS_TTS_VOICE`: supported voice name; defaults to `alloy`.

The configured provider must implement OpenAI-compatible endpoints:
`POST /audio/transcriptions` (multipart audio + model, JSON `text`) and
`POST /audio/speech` (JSON model/voice/input/response_format, audio response).

Never commit an API key, include it in a mobile app, or expose it to browser
JavaScript. For production, proxy speech calls through an authenticated
backend or use a provider credential broker with per-device authorization.

## API flow

1. Create a voice session for a paired device with `POST /voice/sessions`.
2. Send a recorded audio clip as multipart field `audio` to
   `POST /voice/turns/{session_id}`.
3. The response is MP3 audio bytes. The transcript is not returned or stored.
4. Pause, resume or close the session using the matching session endpoint.

The API currently processes bounded audio clips, not continuous low-latency
streaming. Native microphone capture, speaker playback, VAD, wake-word support
and barge-in remain platform-adapter work. Use HTTPS and authentication before
making this API reachable beyond loopback.

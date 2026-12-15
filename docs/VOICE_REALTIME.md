# Real-time voice activity and interruption

The shared voice core includes a bounded energy-based detector for mono
signed 16-bit little-endian PCM frames and a barge-in controller. Native audio
hosts feed frames to the detector and connect the barge-in callback to their
platform playback stop API.

The detector requires consecutive above-threshold frames before declaring
speech and applies a configurable silence hangover before declaring speech
ended. Defaults are starting values; each platform must calibrate for its
microphone, sample rate, frame duration and environment.

The barge-in controller invokes the native stop-playback callback when speech
begins during active playback. It does not itself capture microphone audio,
generate speech, or implement streaming transport.

## Platform integration sequence

1. Request microphone permission and show the active-microphone indicator.
2. Capture bounded mono PCM frames from the native audio API.
3. Feed frames to VoiceActivityDetector and accumulate speech frames in
   bounded memory buffers.
4. On speech end, pass the completed audio segment to the speech recognizer.
5. On speech start during TTS playback, call BargeInController to stop output.
6. Clear temporary buffers when a turn completes, is cancelled, or the
   session is paused or closed.

Continuous full-duplex transport and native hardware integrations remain
separate implementation tasks. Do not claim real-time voice support until
each native platform passes permission, latency, interruption and reconnect
tests on hardware.

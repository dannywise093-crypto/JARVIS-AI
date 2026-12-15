# JARVIS Native Voice Adapter Contract

This contract is shared by all platform tracks. A platform is not voice-ready
until its native implementation passes microphone, permission, recognition,
synthesis, playback, interruption and mute tests on real hardware.

## Pipeline

Native microphone capture -> audio frame/clip -> `SpeechRecognizer` ->
private in-memory intent text -> conversation engine -> `SpeechSynthesizer`
-> native audio playback.

The Python `VoicePipeline` is the platform-neutral orchestration foundation.
It accepts bounded audio input and returns audio output only. The recognized
transcript is an internal transient value and is never part of the response
object or persisted by this module.

## Required native adapter behavior

- Ask for microphone permission through the operating system.
- Show a persistent, unambiguous microphone-active indicator while capturing.
- Provide immediate mute and stop-speaking controls.
- Stop capture when a session is paused, closed, permission is revoked or the
  application loses the required OS audio entitlement.
- Handle audio focus, route changes, interruptions and device removal.
- Never silently switch to typed chat when audio is unavailable.
- Do not persist raw audio or transcripts by default.
- Use authenticated, encrypted transport when audio must leave the device.
- Bound clip size, duration, sample rate and concurrent streams.
- Keep spoken confirmation and capability authorization in the action path.

## Parallel platform bindings

- Windows: WASAPI/native audio session adapter.
- macOS: AVFoundation/Core Audio adapter.
- Linux: PipeWire/PulseAudio/ALSA adapter selected by the host.
- Android: AudioRecord/AudioTrack with runtime permission and foreground-service
  rules where applicable.
- iOS: AVAudioSession/AVAudioEngine with microphone permission and background
  execution constraints.
- Server: configured audio endpoint only; no ambient microphone assumption.
- IoT/network: only hardware with a supported, explicitly authorized audio
  interface; otherwise use a paired controller device for voice I/O.

## Current implementation boundary

The shared adapter contracts and bounded in-memory orchestration are present.
Concrete speech-to-text and text-to-speech providers, native capture/playback,
streaming transport and wake-word detection remain unimplemented. The shared
core now provides an energy-based VAD and a barge-in controller; native hosts
must connect these to actual microphone frames and platform playback APIs. Tests use fake adapters and do not imply real microphone or
speaker functionality.

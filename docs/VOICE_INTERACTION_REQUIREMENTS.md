# JARVIS Voice-Only Conversation Requirements

## Product rule

Conversation with JARVIS is voice-only on every supported platform. The owner speaks; JARVIS responds with synthesized speech. There is no text-chat mode as an alternative conversation channel.

The native interface may show non-conversational visual information such as device status, task progress, connection health, permissions and approval prompts. These visual elements do not turn the product into a text-chat assistant. Text remains valid for configuration, diagnostics, audit records and internal machine-readable data.

## Shared voice pipeline

1. **Audio capture:** native microphone APIs, explicit permission, visible microphone state and mute control.
2. **Speech recognition:** convert the owner's speech to an internal intent representation. Do not expose a typed-chat fallback.
3. **Conversation intelligence:** resolve context, ask spoken clarification questions, plan and apply authorization policy.
4. **Speech synthesis:** generate spoken responses in the configured JARVIS voice.
5. **Audio playback:** native audio APIs with interruption and stop controls.
6. **Session lifecycle:** start, pause, resume and close; session status is visible to the owner.

## Cross-platform implementation

All platform tracks implement the same versioned voice-session contract:
- Windows: native audio capture/playback and managed runtime integration.
- macOS: native audio capture/playback with OS microphone permission.
- Linux: supported audio backends and desktop permission handling.
- Android: native microphone/audio APIs and lifecycle-compliant foreground behavior where required.
- iOS: native audio session APIs and platform background restrictions.
- Servers: voice I/O only where a supported audio endpoint is explicitly configured.
- IoT/network devices: voice input/output only where the hardware and owner-authorized interface support it; otherwise a paired controller device provides the voice interface.

No platform is promised voice capability until its real microphone, recognition, synthesis, playback, permission and interruption tests pass.

## Privacy and safety

- Microphone access is opt-in, visibly indicated and revocable.
- A hardware/software mute and an immediate stop-speaking control must be available.
- Do not retain raw audio or transcripts by default. Any future optional retention requires a separate explicit setting and clear retention period.
- Do not activate microphones covertly or bypass OS permission prompts.
- Spoken requests still pass through device pairing, capability authorization and local confirmation rules.
- High-impact operations require a spoken confirmation and may also require a visible OS-level approval.

## Acceptance criteria

- Conversation input is audio, not a text box.
- All assistant conversational replies are spoken.
- Clarifications, confirmations, errors and task results are available through speech.
- Visual dashboard is limited to status, activity, settings and approvals.
- Mute, pause, resume, stop-speaking and session-close controls work.
- Microphone denial or unavailable audio hardware is reported honestly; the UI must not silently fall back to text chat.
- Cross-device handoff preserves session authorization and does not silently open a microphone on another device.

## Implementation status

The shared voice-session lifecycle foundation is implemented. Native microphone adapters, speech recognition, speech synthesis, audio streaming and production voice model integration are not yet implemented. A session contract is not evidence of a working voice assistant.

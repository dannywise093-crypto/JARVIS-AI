# Bounded audio frame channel

JARVIS now has a platform-neutral, in-process audio frame channel for native
capture/playback adapters. It provides:

- FIFO frame ordering with monotonically increasing sequence numbers.
- Explicit mono 16-bit PCM format allowlisting at supported sample rates.
- Per-frame, queue-depth, and total-buffer byte limits.
- Backpressure: publishers receive `BufferError` rather than allowing memory
  growth when a consumer falls behind.
- Close semantics that discard queued audio and reject further publication.

This is a transport primitive only. It does not open microphones, play audio,
create a WebSocket, or provide remote connectivity. A future network host must
authenticate the paired device, verify its scoped voice permission, use TLS,
enforce message deadlines/rate limits, and bind the channel to one live voice
session before accepting frames. Native hosts must request microphone
permission and show a visible recording indicator. Voice remains audio-in /
audio-out only; transcripts are not returned to clients or persisted by this
channel.

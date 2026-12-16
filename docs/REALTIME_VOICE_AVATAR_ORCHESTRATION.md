# Real-Time Voice, Avatar and Agent Coordination Integration

## Goal

Evolve the existing JARVIS control plane into a cross-platform, voice-first command system with a live animated avatar and coordinated AI workers. Preserve the current FastAPI service, owner authentication, device pairing, capability permissions, task records and platform-neutral adapter contracts. The interface is a control surface; it must not become a separate assistant brain.

This document is an implementation contract and phased integration plan. It does not claim that streaming voice, a rendered avatar, or external agent execution is already operational.

## Product experience

- Voice is the primary conversation channel. No text-chat-first redesign.
- A responsive command-center interface contains an animated JARVIS orb/avatar, live listening/thinking/speaking states, spoken responses, task progress, and a neural view of registered workers and paired devices.
- A user can interrupt speech (barge-in), pause/stop an active task, and see when a task is waiting for approval.
- The same JARVIS identity, memory, policy and task state are shared across authorized browser clients and future platform agents.
- The visual avatar is an interface renderer, not a second model or an authority-bearing agent.

## Target architecture

### 1. Experience client

Create a dedicated web client under `web/command-center/` (or a separate frontend package if the build system requires it):

- Voice stage: microphone permission, audio capture, live transcript preview, spoken output, mute/stop and interruption controls.
- Avatar renderer: animated 2D/3D face or orb, lip-sync driven by actual speech timing, listening/thinking/speaking/idle states.
- Neural map: live status of the central core, connected device agents, and AI workers.
- Task cards: plan, delegated subtasks, worker status, approval requests, results and failures.
- Admin settings remain behind the existing owner session. Do not expose tokens or private diagnostics to public visitors.

### 2. Real-time voice gateway

Extend the current clip-based `VoicePipeline` with a separate streaming transport:

- Authenticated WebSocket session bound to an approved device/session identity.
- Small bounded audio frames, explicit session start/end, heartbeat and reconnect handling.
- Voice activity detection and turn detection.
- Full-duplex playback with barge-in: new user speech cancels or pauses current synthesis cleanly.
- Provider interface supports realtime speech-to-speech services and local STT/LLM/TTS services without coupling the core to one vendor.
- Preserve the existing rule: raw audio and transcripts are not persisted by default. Any optional memory is text-only, explicit, bounded and covered by the existing privacy policy.
- Never place provider credentials in browser JavaScript. The gateway holds provider credentials server-side.

### 3. Avatar service

Keep rendering separate from the FastAPI control plane:

- Define an `AvatarRenderer` contract for avatar selection, session lifecycle, speech visemes/timing, animation state and health.
- Stream rendered frames to authorized clients using WebRTC (with a documented fallback to a lightweight CSS/SVG orb where GPU rendering is unavailable).
- Treat GPU rendering as an optional sidecar/service. The existing Render web service is not assumed to have an NVIDIA GPU.
- Use original or properly licensed avatar assets. Do not clone a real person's face or voice without their explicit permission.
- Do not copy AVTR-1 model weights or renderer code until its separate model/renderer terms are reviewed; the Jarvis-Live repository's MIT license does not override the separate AVTR-1 terms.

### 4. AI coordination layer

Build an explicit worker registry and coordinator on top of the existing task and permission systems:

- Worker contract: identity, provider, capabilities, availability, health, task input/output schemas and cancellation.
- Coordinator: classify goal, create a bounded plan, assign independent subtasks, run permitted workers concurrently, collect evidence/results, resolve conflicts and produce one final spoken response.
- Workers are pluggable. Initial adapters can represent configured local or remote coding/research agents, but no provider is assumed installed just because it appears in the UI.
- Every worker call goes through the same capability and permission policy as device actions.
- Workers receive only the minimum context required for their subtask; secrets and unrelated personal data are excluded.
- High-impact device operations require the owner's explicit confirmation before dispatch. Worker output is untrusted input and must be validated before it can become an action.
- Cancellation propagates to child tasks. Partial failures remain visible; the coordinator must not invent success.

### 5. Device and deployment topology

Keep the current cross-platform direction:

- Central JARVIS control plane remains the authority for identity, task coordination, policy and shared state.
- Windows, macOS, Linux, Android, iOS, servers and supported IoT devices connect through separately installed, authenticated, permission-scoped agents.
- Browser/mobile clients are remote interfaces to the same core, not independent brains.
- The avatar renderer and realtime voice gateway may run as separately deployable services. Cloudflare can route secure traffic, but it is not a substitute for the persistent media/agent runtime.
- Do not claim universal device control until each platform adapter is implemented, paired and tested.

## Phased delivery

### Phase A — Contracts and security
- [ ] Add voice streaming protocol and session state machine.
- [ ] Add worker/agent registry, task graph and cancellation contracts.
- [ ] Add avatar renderer interface and renderer health state.
- [ ] Add WebSocket authentication, origin checks, rate limits and session expiry.
- [ ] Add tests for permission enforcement, cancellation, reconnects and invalid provider events.

### Phase B — Voice-first command center
- [ ] Replace the current browser speech-recognition demo with the authenticated streaming client.
- [ ] Add live state indicators, interrupt/stop, transcript preview and spoken responses.
- [ ] Keep owner login and operational diagnostics protected.
- [ ] Add accessible controls and a graceful no-microphone/no-streaming fallback.

### Phase C — Coordinated workers
- [ ] Implement worker discovery and truthful online/offline status.
- [ ] Add bounded parallel subtask execution and a task timeline.
- [ ] Add approval cards and safe cancellation.
- [ ] Connect worker results to the shared JARVIS memory/task/event stores.

### Phase D — Animated avatar
- [ ] Ship an original lightweight animated orb/avatar fallback first.
- [ ] Add WebRTC renderer integration as an optional sidecar.
- [ ] Synchronize mouth/viseme animation to outgoing speech.
- [ ] Verify CPU/GPU resource limits and remote-client performance.

### Phase E — Platform expansion
- [ ] Add and test desktop/mobile device agents independently.
- [ ] Connect each agent to the central identity and permission system.
- [ ] Verify multi-device operation with real paired devices before enabling any new capability.

## Upstream project review and license boundaries

The integration is inspired by the capabilities and interaction patterns of these projects, not a wholesale copy of their repositories:

- `samukbg/Jarvis-Live`: real-time voice, interruption, live avatar, agent delegation, neural map and task cards. Its top-level repository is MIT, but the avatar renderer/model has separate terms (including non-commercial restrictions); those components require separate review.
- `eadmin2/jarvis_ai`: live transcription, streaming spoken responses, approval/stop controls, status panels and privacy-conscious HUD patterns. Its repository declares MIT; retain the copyright/license notice for any code actually reused.
- `BroJustLeaveMeAlone/Jarvis-Project`: local-first shared intelligence core, voice-first interface, persistent context and integrations. A license was not verified during this review, so do not copy its source code, UI assets or other protected materials unless its license is confirmed.

Use original JARVIS code for the new implementation wherever practical. Maintain a `THIRD_PARTY_NOTICES.md` before adding any upstream source, model, avatar, font, sound or other asset. Each component keeps its own license and usage limits.

## Acceptance criteria

The feature is not complete until all of the following are demonstrated:

1. An authenticated user can speak naturally and receive streamed spoken responses without relying on browser-only speech synthesis.
2. The user can interrupt JARVIS mid-response and the audio stops promptly.
3. The avatar visibly reflects real listening, thinking and speaking states; lip-sync follows the actual audio stream.
4. At least two separately registered worker adapters can receive independent subtasks, report progress and return structured results.
5. The coordinator produces one result, reports partial failures and supports cancellation.
6. Device operations still require a paired device, declared capability and policy approval.
7. Unauthorized WebSocket/API requests are rejected; credentials never appear in frontend bundles or logs.
8. Tests and deployment checks pass, and the live service is verified before the UI reports a capability as online.

## Current baseline

The repository currently has a FastAPI control plane, owner login, a browser orb prototype, a clip-based speech adapter, voice sessions, task planning and device pairing. The current browser voice path uses browser speech recognition/synthesis and the backend's ordinary `/chat` route. It is not yet a continuous realtime voice session, a rendered avatar, or a multi-agent execution system. The new work must replace these prototypes incrementally without breaking the existing control plane.


## Administrator-only command center requirement

All JARVIS product controls and operational views belong inside the existing authenticated `/admin` experience. Do not create a separate public assistant dashboard or expose worker/device controls on the public landing page.

The administrator command center is the single user-facing home for:
- the JARVIS avatar and voice conversation;
- voice session controls, microphone state, interruption, mute and audio output;
- realtime connection/provider health and voice configuration status (never provider secrets);
- worker registry, coordination status, delegated tasks, results, errors and cancellation;
- device inventory, pairing approvals, permissions, capability status and revocation;
- system awareness, task history, event/audit timeline and deployment/service health;
- administrator settings and security/session controls.

Access rules:
- The login shell may be reachable at `/admin`, but all administrative data and actions must remain inaccessible until a valid owner session is established.
- Every admin API and WebSocket handshake must independently validate the owner session; hiding a frontend panel is not authorization.
- Do not send admin tokens, provider credentials, device credentials or private diagnostics to browser storage or public responses.
- The public root page must remain a minimal public health/landing response and must not reveal admin-only information.
- If the admin session expires or the owner signs out, close voice sessions, stop playback, cancel active UI subscriptions and disconnect admin WebSockets.
- All features should appear in the admin page with truthful states such as planned, unavailable, connecting, online, degraded or offline. Never display a feature as operational until its backend/provider/adapter is installed and health-checked.

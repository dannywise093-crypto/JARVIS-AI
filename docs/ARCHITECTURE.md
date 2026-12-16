# JARVIS Architecture — Universal Device Control

## Product definition
JARVIS is an internal device-control platform. Its primary job is to establish trusted connections to devices, expose a safe inventory of their capabilities, route authorized operations through platform adapters, and coordinate workflows. Conversational AI is an optional command interface, not the core product.

## Layers
1. **Control plane:** FastAPI API, task lifecycle and central device registry.
2. **Identity and pairing:** explicit owner-approved enrollment, short-lived verification codes and per-device bearer credentials.
3. **Transport:** authenticated channels appropriate to each platform (future implementations).
4. **Adapter layer:** platform-specific implementations behind `DeviceAdapter`.
5. **Capability registry:** allowlisted, namespaced operations; no arbitrary shell or code execution.
6. **Policy and audit:** scoped permissions, explicit confirmation and records of consequential operations.
7. **Automation/orchestration:** multi-step workflows across paired devices.
8. **Optional intelligence:** language understanding and planning can request capabilities through the same policy layer.

## Pairing API
- `POST /pairing/request` — a companion submits its device identity and proposed capabilities; JARVIS returns a short-lived six-digit verification code and request ID.
- `POST /pairing/approve` — the owner approves the displayed device by submitting the request ID and code. On success, JARVIS registers it and returns a random per-device token once.
- `GET /devices` and `GET /devices/{device_id}` — list and inspect enrolled devices.
- `POST /devices/{device_id}/heartbeat` — device-token-authenticated heartbeat; updates last-seen time.

Pairing requests expire after five minutes, allow at most five failed code attempts, and cannot be reused after approval. Device tokens are stored as SHA-256 hashes in memory, not persisted. The heartbeat endpoint requires the matching token in `X-Jarvis-Device-Token`. This is an initial local pairing foundation, not production-grade identity management.

## Current endpoints
- `GET /health` — runtime health and version.
- `GET /system/awareness` — bounded, read-only snapshot of paired-device heartbeat status, recent/active task lifecycle and actually installed capabilities.
- `GET /capabilities` — installed and planned capabilities.
- `POST /pairing/request`, `POST /pairing/approve` — local owner-approved pairing flow.
- `GET /devices`, `GET /devices/{device_id}` — device inventory.
- `GET /android/apps` — Android package allowlist.
- `POST /android/launch/prepare` — prepare an allowlisted launch request after confirmation; does not launch the app.
- `GET /memory/recent`, `POST /chat` — optional assistant interface.
- `POST /tasks/plan`, `POST /tasks` — inspect and store task plans.

## Security boundaries
The registry does not scan networks or silently enroll devices. Pairing and approval endpoints are intended only for a controller bound to loopback. Keep the service bound to `127.0.0.1`; do not expose it to a LAN or the internet until controller authentication, encrypted transport, rate limiting, durable revocation and audit logging exist. The token currently authenticates only the local heartbeat endpoint. No remote device operations are enabled.

Each adapter must authenticate its target device, validate every capability and argument, enforce timeouts, return structured results, and never expose a general-purpose command execution endpoint. Sensitive operations must show the exact target and operation and require user confirmation.

## Not yet implemented
Durable registry, controller login, device-token authentication middleware, token rotation/revocation, encrypted remote transports, actual Android app launch bridge, Windows/Linux/macOS adapters, network/hardware adapters, audit event store and cross-device workflow execution.


## Persistent device manager and connection health
The device registry stores paired-device identity, platform, adapter name, declared capabilities and last authenticated heartbeat in SQLite. Set `JARVIS_DEVICE_DB_PATH` to choose its database file (default: `data/devices.sqlite3`). Set `JARVIS_DEVICE_OFFLINE_AFTER_SECONDS` to tune the online threshold (default: 90 seconds). A paired device is reported online only while its last authenticated heartbeat is within that window; newly paired devices are offline until their first heartbeat. Restarting JARVIS does not erase the device inventory.

## Concurrent multi-device orchestration
`MultiDeviceOrchestrator` accepts a bounded batch of explicitly confirmed operations, validates each target device and its declared capability, and dispatches installed adapter handlers concurrently. It returns per-operation success/failure results. It is an orchestration foundation only: real platform adapters and secure transports must be installed before physical-device operations can occur. Each operation is confirmed separately; batch execution does not bypass device permissions.


## Platform-neutral runtime manager
The runtime registry is a central inventory of adapters that are actually installed. It lists Android, iOS, Windows, Linux, macOS, server, IoT and network targets together; this is a support matrix, not a claim that every connector is already implemented. No platform is the primary product or a prerequisite for another.

A platform adapter implements the shared runtime contract (connect, disconnect, status, invoke) and advertises its implemented capabilities. The runtime manager dispatches only when the target is paired and online, the capability is declared by that device and implemented by the installed adapter, and the user has explicitly confirmed the operation. Unsupported platforms and capabilities fail closed. The first milestone establishes these shared contracts before any one operating system is prioritized.


## Universal communication layer
Transport providers are registered independently of platform runtimes. The shared message envelope carries a device identity, namespaced capability, issue time, unique message ID, nonce and structured arguments. HMAC-SHA256 signing and a bounded replay cache provide message-integrity and freshness primitives for adapter implementations. Production adapters must use unique per-device keys held in OS hardware-backed keystores or an equivalent secret manager, TLS or another authenticated encrypted channel, key rotation and revocation. The current primitives are not themselves a deployed network transport and do not make the local API safe to expose publicly.

Transport and runtime providers are separate: a device may be reached over different approved transports while retaining the same platform adapter contract. Provider inventory reports only transports actually registered at runtime.


## Persistent situational awareness
The awareness layer aggregates the SQLite-backed paired-device inventory, bounded recent task history and the live capability registry into a single read-only snapshot. It distinguishes online and offline devices using authenticated heartbeat freshness and reports planned/running task records separately from completed work. The endpoint does not scan for devices, execute tasks or imply that a listed platform has a working adapter. Its output is observational and is not a substitute for an authenticated event stream; live push updates, durable audit events and real-time adapter telemetry remain future work.


## Event-driven system timeline
JARVIS now has a durable SQLite event store and an in-process observer bus. Pairing approvals, device transitions from offline to online, task creation, task completion and task blocking publish structured events. The `GET /events` endpoint returns a bounded newest-first timeline, and `GET /system/awareness` includes a recent event snapshot. Subscriber exceptions are isolated so one observer cannot prevent other observers from receiving a published event. Events intentionally exclude device access tokens and other credentials.

This is an initial event foundation, not a distributed message broker or push-notification service. Device disconnect detection still depends on heartbeat age and is not emitted as a transition until a later monitor is implemented. Cross-process delivery, event retention policies, authenticated streaming and durable audit controls remain future work.


## Central runtime status API

- `GET /runtime/platforms` returns the supported platform matrix and the adapters actually registered in this process.
- `GET /runtime/status` separates central control-plane health from remote agent availability. An online API does not mean any remote computer is connected or controllable.
- The central JARVIS system is not distributed as an Android APK. Device agents are separate platform integrations and must use the shared authenticated identity, transport, capability and permission contracts.

These endpoints are protected by the normal JARVIS API bearer-token middleware. The current registry starts empty; no platform is reported as installed until a concrete adapter is registered.

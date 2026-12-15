# JARVIS Native Application and Background Runtime Architecture

## Product direction

JARVIS is a platform-independent system with native user experiences and managed background runtimes. A terminal is a development and diagnostics tool only; it is not the user's operating interface.

The platform categories are first-class targets: Windows, Linux, macOS, Android, iOS, servers, IoT and supported network equipment. No platform is the system's architectural center. Each platform receives a native host/runtime adapter appropriate to its operating-system lifecycle and permission model.

## System layers

1. **JARVIS Core** — platform-neutral intelligence, policy, task planning, orchestration, memory and event contracts.
2. **Runtime Host** — lifecycle-managed process/service that starts, stops, reports health and hosts approved core capabilities. It must not depend on an interactive terminal.
3. **Native Application** — user-facing dashboard, conversation, device inventory, task review, approvals, settings and diagnostics.
4. **Platform Adapters** — OS-specific integrations implemented only through documented APIs and explicit user permissions.
5. **Secure Control Channel** — authenticated, encrypted, replay-resistant communication between the UI, runtime and paired devices.
6. **Update and Recovery** — signed updates, health checks, bounded restart policy and recoverable state.

## Lifecycle contract

Every platform runtime must expose:
- install / uninstall through the platform's supported installer;
- start / stop / restart through the platform's service manager or application lifecycle;
- health and version;
- explicit pairing and revocation;
- permission and capability inventory;
- graceful shutdown and bounded recovery.

The native UI must display whether the runtime is installed, running, degraded or unavailable. It must never pretend an unimplemented adapter is operational.

## Safety and security requirements

- Bind local development APIs to loopback until controller authentication, TLS, authorization, rate limits and audit logging are complete.
- No arbitrary shell execution, covert monitoring, network scanning or bypass of OS permission boundaries.
- Consequential actions require a clear preview and explicit user approval.
- Microphone, camera, location, accessibility and device-control permissions are opt-in, visible and revocable.
- Device pairing uses a trusted approval flow; credentials are stored in platform keystores, never in source code or ordinary logs.
- Background work follows each OS's supported service rules, battery policies and user-visible indicators.

## Current implementation status

- The Python JARVIS Core/API and platform-neutral orchestration foundations exist.
- Device inventory, event timeline, situational awareness and decision-policy foundations exist.
- The Android directory currently contains an early companion app that only checks a local Python API. It is not yet the complete product UI or an independent background runtime.
- No production-grade cross-platform runtime host, secure remote transport, voice interface or full native device adapters are claimed yet.

## Parallel platform delivery

JARVIS development proceeds across all target families in parallel, not as an Android-first sequence. The shared core, protocol, security model and dashboard are built once; platform teams/implementation tracks build their native hosts and adapters against the same contracts.

Parallel implementation tracks:
- **Desktop:** Windows, macOS and Linux native application shells, managed runtime hosts, OS permission integrations and capability adapters.
- **Mobile:** Android and iOS native companion apps, lifecycle-aware agents and permission-scoped capabilities.
- **Infrastructure:** server runtime, IoT connectors and supported network-equipment adapters.
- **Shared systems:** device identity/pairing, authenticated transport, capability schema, audit trail, multi-device coordinator, UI and cross-platform conformance tests.

All tracks begin together. A platform is marked supported only after its own build, permission, pairing, security, reconnect, revocation and real-device tests pass. A scaffold or compiling UI is not counted as a working device agent. Features unavailable on a platform remain clearly marked unsupported rather than simulated.

The shared lifecycle contract, native shells, managed hosts, secure transport and adapters are developed concurrently against versioned interfaces. Voice-only conversation is a core product requirement on every platform. Native microphone, speech-recognition, speech-synthesis and playback adapters are developed in parallel with platform permission and privacy flows. There is no text-chat fallback; visual UI is reserved for status, activity, settings and approvals.

The application shell is a native front end to the universal system, not a replacement for the shared core and not an Android-only architecture.

## Authorized multi-device control model

JARVIS is intended to operate devices that the owner has explicitly paired and is authorized to administer. "Connected" means enrolled, authenticated and currently reachable; it does not mean unrestricted access to every function of the device.

### Device agent and capability adapters

Each supported device runs or exposes a platform-appropriate JARVIS agent/connector. The agent:
- identifies the device and its platform/version;
- authenticates to the JARVIS control plane using a device-specific, revocable identity;
- reports health, connectivity and only the capabilities actually available;
- receives signed, scoped task requests and returns structured results;
- enforces local OS permissions and policy even if the cloud controller requests more.

Capabilities are declared individually (for example: read device status, launch an app, manage an approved file location, show a notification, control approved media, or invoke an OS accessibility action). A capability is never inferred from the device being online.

### Multi-device orchestration

The shared coordinator may run independent approved tasks on several paired devices concurrently. Every task is bound to a target device, a declared capability, a time/resource limit and an audit record. The UI shows the target, requested operation, permission required and outcome. High-impact operations require a fresh confirmation on the controlling device or target device.

### Phone support

Android support is implemented through a native companion/agent and documented Android APIs. The owner must grant each permission explicitly. The Android adapter may expose only functions allowed by Android and the app's granted permissions; background execution must follow Android foreground-service and battery rules. It must not silently bypass the lock screen, permissions, app sandbox or platform security.

iPhone/iPad support requires a separate iOS app and is constrained by Apple's app sandbox, entitlements and background-execution rules. It cannot promise the same system-wide controls as a desktop OS.

### Desktop and other platforms

Windows, macOS and Linux require separate signed runtime hosts and platform adapters. Each uses supported service managers, accessibility frameworks, automation APIs and OS authorization prompts. Servers, IoT and network equipment require their own supported management interfaces and credentials supplied by the owner.

### Security boundary

- No remote shell or arbitrary command endpoint is exposed to the web dashboard.
- Cloudflare is a secure rendezvous/API edge, not a magic bridge into a device. Paired agents initiate authenticated outbound connections; the controller authorizes narrowly scoped requests.
- Use per-device credentials, TLS, replay protection, revocation, rate limits and append-only audit events.
- The cloud dashboard cannot read private device data or issue actions unless the paired agent has explicitly exposed that capability.
- A device can be disconnected or revoked locally at any time.

### Acceptance criteria

A platform is not marked "supported" merely because its UI builds. It must pass pairing, authentication, capability discovery, permission denial, approved action, multi-device concurrency, disconnect/reconnect, revocation and audit tests on real hardware. The dashboard must distinguish implemented, permission-denied, unsupported and offline capabilities.

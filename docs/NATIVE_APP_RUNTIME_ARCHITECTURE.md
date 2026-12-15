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

## Delivery sequence

1. Define and test the shared runtime lifecycle and health contract.
2. Build the native application shell around honest runtime/device status and task approval.
3. Implement a managed runtime host per platform using that platform's supported service model.
4. Connect the UI and runtime through authenticated local IPC; add remote pairing only after secure transport is ready.
5. Add platform adapters incrementally, with tests and explicit capability declarations.
6. Add optional voice interaction and multimodal controls with user-visible permissions.

The application shell is a native front end to the universal system, not a replacement for the shared core and not an Android-only architecture.
# JARVIS Architecture — Universal Device Control

## Product definition
JARVIS is an internal device-control platform. Its primary job is to establish trusted connections to devices, expose a safe inventory of their capabilities, route authorized operations through platform adapters, and coordinate workflows. Conversational AI is an optional command interface, not the core system.

## Layers
1. **Control plane:** FastAPI API, task lifecycle and central device registry.
2. **Identity and pairing:** device identity, explicit pairing, trust state and revocation (pairing protocol is future work).
3. **Transport:** authenticated channels appropriate to each platform (future implementations).
4. **Adapter layer:** platform-specific implementations behind `DeviceAdapter`.
5. **Capability registry:** allowlisted, namespaced operations; no arbitrary shell or code execution.
6. **Policy and audit:** scoped permissions, explicit confirmation and records of consequential operations.
7. **Automation/orchestration:** multi-step workflows across paired devices.
8. **Optional intelligence:** language understanding and planning can request capabilities through the same policy layer.

## Device adapter contract
An adapter identifies its platform and adapter ID, and implements connect, disconnect, status and invoke. An adapter must authenticate the target device, validate every capability and argument, enforce timeouts, return structured results, and never expose a general-purpose command execution endpoint.

## Current endpoints
- `GET /health` — runtime health and version.
- `GET /capabilities` — installed and planned capabilities.
- `GET /devices` — inventory of explicitly paired devices (currently empty).
- `GET /devices/{device_id}` — one registered device.
- `GET /android/apps` — Android package allowlist.
- `POST /android/launch/prepare` — prepare an allowlisted launch request after confirmation; does not launch the app.
- `GET /memory/recent` — recent local conversation records.
- `POST /chat` — basic conversation endpoint.
- `POST /tasks/plan` and `POST /tasks` — inspect and store task plans.

## Connection and safety boundaries
The registry does not scan networks or silently enroll devices. Only explicitly paired devices may be registered. The present API exposes inventory reads only; no public device-enrollment endpoint or remote execution endpoint is enabled. Keep the service bound to `127.0.0.1` until authenticated pairing, transport security, authorization and audit controls are implemented.

A connected device can expose only capabilities its adapter explicitly implements and the operating system/vendor permits. Sensitive operations must show the exact target and operation and require user confirmation.

## Current implementation status
Implemented: control-plane API, explicit capability registry, permission policy, persistent tasks, Android package allowlist, native Android companion connection-check foundation, paired-device record model, in-memory device inventory, and adapter protocol.

Not yet implemented: cryptographic pairing, durable device registry, authenticated transports, actual Android app launch bridge, Windows/Linux/macOS adapters, network-device adapters, hardware/IoT adapters, remote operations, audit event store and cross-device workflow execution.

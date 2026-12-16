# JARVIS — Engineering Roadmap

## Phase 1 — Control-plane foundation
- [x] Repository and Python control-plane scaffold
- [x] Capability registry and permission policy
- [x] Persistent task lifecycle
- [x] Android package allowlist and launch-request preparation
- [ ] Cross-platform device-agent packaging and lifecycle manager
- [x] Central paired-device inventory model and read API
- [x] Platform adapter interface
- [x] Short-lived pairing requests and owner approval
- [x] Per-device random token issuance (in-memory hash only)
- [ ] Verify latest Python and Android CI runs
- [x] Durable SQLite device registry (paired identity and declared capabilities)
- [ ] Audit event store

## Phase 2 — Trust and connectivity
- [ ] Controller authentication and protected approval screen
- [ ] Device-token authentication middleware
- [ ] Cryptographic device identity, token rotation and revocation
- [ ] Encrypted authenticated transport and replay protection
- [x] Authenticated heartbeat and online/offline status derived from configurable timeout
- [ ] Permission scopes per device and capability

## Phase 3 — Cross-platform device-agent foundation
- [ ] Shared agent enrollment and authenticated heartbeat protocol
- [ ] Agent lifecycle manager for desktop, mobile and server operating systems
- [ ] Read-only device status through supported platform APIs
- [ ] Visible operation history and failure reporting

## Phase 4 — Computer integrations
- [ ] Linux companion service with restricted capabilities
- [ ] Windows companion service with restricted capabilities
- [ ] macOS adapter where supported
- [ ] File transfer with explicit source/destination approval
- [x] Concurrent multi-device operation orchestration foundation (adapter handlers still required)

## Phase 5 — Network and hardware
- [ ] Authenticated network-device adapters
- [ ] Smart-home and IoT integrations using vendor-supported protocols
- [ ] USB and Bluetooth integrations where supported
- [ ] Hardware-specific driver/provider modules

## Phase 6 — Optional intelligence and interface
- [x] Responsive web command dashboard foundation
- [ ] Voice input/output as optional interface providers
- [ ] Optional local and cloud reasoning providers
- [ ] Natural-language-to-capability planning with review before execution

## Non-negotiable engineering rules
Only connect to devices the operator owns or is authorized to administer. No covert monitoring, unauthorized access, bypassing platform security, or mind control. Do not expose unauthenticated remote control. Consequential actions must be visible, scoped and confirmed.


## Cross-platform implementation strategy
- [ ] Define shared runtime contracts and installed-adapter inventory across Android, iOS, Windows, Linux, macOS, servers, IoT and network equipment
- [ ] Implement and test platform adapters in parallel workstreams; do not make Android the prerequisite or first-class core
- [x] Expose central `/runtime/platforms` and `/runtime/status` APIs with truthful installed/pending states
- [x] Remove Android APK build workflow and Android voice-app entry point
- [ ] Add secure transport and capability parity tests for each adapter before enabling operations
- [ ] Publish a truthful per-platform capability matrix based only on implemented and tested features

The runtime registry and guarded dispatch foundation are now present. Platform entries marked supported are target categories only; an adapter is operational only after it is installed and registered.

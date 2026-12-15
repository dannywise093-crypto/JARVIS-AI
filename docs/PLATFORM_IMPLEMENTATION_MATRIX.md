# Cross-platform implementation tracks

All platform families start in parallel against the shared JARVIS device protocol and capability contract.

| Target | Native host track | Integration boundary | Current status |
|---|---|---|---|
| Windows | Windows desktop app + managed service host | Windows-supported APIs, services and user-consented accessibility | Planned; not yet a working agent |
| macOS | macOS app + launch-managed host | App sandbox, permissions, launch services and approved automation APIs | Planned; not yet a working agent |
| Linux | Desktop app + systemd/user-service host | D-Bus, desktop portals and explicitly granted interfaces | Planned; not yet a working agent |
| Android | Kotlin companion + lifecycle-aware agent | Android APIs, runtime permissions and foreground-service rules | Early UI shell exists; full agent not implemented |
| iOS/iPadOS | Native companion app | iOS app sandbox, entitlements and permitted background modes | Planned; not yet a working agent |
| Servers | Headless managed runtime | Owner-configured service manager and scoped management APIs | Planned; not yet a working agent |
| IoT | Device-class connector/agent | Vendor-supported APIs and owner-authorized credentials | Planned; connector-specific |
| Network equipment | Per-vendor connector | Documented management APIs and least-privilege credentials | Planned; connector-specific |

## Shared implementation requirements

Every track implements the same versioned message envelope, device identity, heartbeat, capability advertisement, task result, revocation and audit semantics. Platform-specific code may expose different capabilities; it must never claim a capability that the OS, device and installed adapter cannot actually perform.

A connected device is not automatically controllable. Each action must pass controller authorization, device-side capability checks, local OS permission checks and any required user confirmation. No arbitrary shell, hidden surveillance, permission bypass or remote lock-screen bypass is part of this design.

## Parallel acceptance gates

1. Builds and launches using the platform's normal installed application/service experience, not a terminal as the end-user interface.
2. Enrolls with a unique revocable device identity.
3. Authenticates and exchanges protocol v1 messages over an encrypted channel.
4. Reports only installed capabilities and current permission state.
5. Rejects expired, replayed, mis-targeted and unauthorized requests.
6. Requires local confirmation for sensitive capabilities.
7. Handles offline, reconnect, revoke and upgrade states.
8. Passes platform-specific tests on real hardware before being marked supported.

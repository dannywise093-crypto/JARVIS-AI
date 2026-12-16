# JARVIS Device Agent Protocol v1.0

## Purpose

A common, transport-neutral contract for separately installed device agents.
The central JARVIS control plane coordinates approved capabilities; the
platform agent performs only operations implemented for that operating system
and explicitly granted by its owner.

## Architecture

1. Identity: each enrolled agent has a stable device ID, platform and agent version.
2. Pairing: enrollment requests do not receive the verification code. The
   trusted owner reviews pending device details using a separate
   `JARVIS_PAIRING_OWNER_TOKEN`, then approves with that code. The agent
   receives a one-time-issued device credential; only a one-way hash is
   persisted by the control plane. Never place the owner token on device agents.
3. Transport: HTTPS is the initial remote transport. Local transports
   (USB/Bluetooth/LAN) may be added behind the same message contract.
4. Authorization: every operation is checked against the paired device,
   its advertised capability, owner policy and local OS permission.
5. Execution: the agent runs only a named, implemented capability. Never
   interpret payloads as shell commands, scripts or arbitrary code.
6. Audit: report accepted/rejected operations and outcomes using message IDs;
   avoid logging secrets, microphone content or private payloads.

## Message envelope

Every message carries:
- protocol_version: currently 1.0
- message_id: unique request/result correlation ID
- message_type: one of hello, heartbeat, capability.report,
  operation.request, operation.result, event.report
- device_id: paired device identity
- capability: namespaced capability such as system.status, when relevant
- payload: bounded JSON object

Messages with unsupported versions, types, malformed identifiers or payloads
over 64 KiB must be rejected.

## Operation lifecycle

operation.request -> authentication -> capability allowlist -> permission
check -> user confirmation when required -> local execution -> operation.result.

A result reports accepted, a status (queued, completed, denied or failed),
a bounded result object and an optional non-sensitive error code.
The same message ID must not cause an operation to execute twice; adapters
must implement idempotency for operations with side effects.

## Required security properties

- TLS for network transport; never transmit bearer tokens in URLs.
- Per-device credentials, revocable by the owner; rotate credentials after
  suspected exposure.
- Least-privilege OS permissions and capability allowlists.
- Explicit confirmation for consequential actions (account changes, file
  deletion, purchases, communications, device settings and physical-world
  effects).
- Rate limits, payload limits, replay protection and audit events.
- No stealth, bypass of platform security, credential harvesting or
  unapproved control of third-party devices.
- The agent must expose a visible connected/active state and a local stop
  control.

## Platform implementation status

This document is a shared contract, not proof that an agent exists. Windows,
macOS, Linux, Android, iOS, server and IoT agents must each be implemented,
signed where applicable, installed and tested independently. Device execution
remains disabled until an authenticated adapter is verified.

## Python reference types

jarvis.devices.protocol contains typed identity, message, capability,
result and DeviceAgent interface definitions. It validates message shape
only; it is not an execution engine or network server.

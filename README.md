# JARVIS — Universal Device Control System

JARVIS is a modular internal control plane for connecting to, managing and operating computers and compatible devices that Danny owns or is authorized to administer. It is **not primarily an AI app**. AI is an optional interface module; the core product is the device, adapter, transport, permissions and automation infrastructure.

## Core design

- **Control plane:** central API, device inventory, task orchestration and audit-friendly operation boundaries.
- **Device adapters:** separate implementations for Android, Windows, Linux, macOS, servers, network equipment and compatible IoT hardware.
- **Transport layer:** authenticated local-network, USB, Bluetooth or vendor-supported connections where available.
- **Capability engine:** only explicitly implemented operations can run; no arbitrary command execution.
- **Security:** pairing, device identity, scoped permissions, user confirmation for consequential actions and visible activity.
- **Automation:** coordinate approved operations across paired devices.
- **Optional intelligence:** natural-language interpretation and planning can sit on top of the control plane without being required for core operation.

A universal system cannot bypass the security model of every operating system or hardware vendor. Each platform needs its own supported adapter, drivers, APIs and permissions.

## Current implementation

- FastAPI local control plane and health endpoint.
- SQLite conversation and task storage.
- Explicit capability registry and permission gates.
- Android package allowlist and confirmation-gated launch-request preparation.
- Cross-platform runtime contracts for Android, iOS, Windows, Linux, macOS, servers, IoT and network targets; platform agents remain separate from the central system.
- Initial paired-device inventory and a typed adapter contract.
- Device inventory currently starts empty; automatic network scanning and remote device execution are not implemented.

## Quick start

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn jarvis.api.server:app --host 127.0.0.1 --port 8000
```

Check `http://127.0.0.1:8000/health` and `http://127.0.0.1:8000/devices`.

## Cross-platform runtime

JARVIS is delivered as a central control plane plus separately installed, permission-scoped device agents. It is not an Android APK or Android-first application. Each operating system requires its own supported agent and adapter; platform names in the support matrix do not imply those agents are already available. No universal remote-control capability is enabled until authenticated adapters are installed and verified.

## Development

```bash
pip install -r requirements-dev.txt
pytest
```

See `docs/ARCHITECTURE.md` and `docs/ROADMAP.md`.


## Voice conversation

JARVIS is designed for voice-only conversation. The shared voice pipeline now
has configurable OpenAI-compatible speech recognition and speech synthesis
adapters, plus authenticated paired-device session endpoints. Configure the
speech provider in a private environment file using the variables documented
in `.env.example`; never commit real credentials.

- `GET /voice/status` reports whether speech providers are configured.
- `POST /voice/sessions` creates a session for an authenticated paired device.
- `POST /voice/turns/{session_id}` accepts a bounded audio clip and returns
  spoken MP3 audio; recognized text is not returned or persisted.
- Session pause, resume and close endpoints are available.

This is currently bounded clip-based voice interaction, not continuous
full-duplex conversation. Native microphone/speaker adapters, streaming,
voice activity detection and interruption handling are still being built.
See `docs/VOICE_PROVIDER_SETUP.md` and `docs/VOICE_ADAPTER_CONTRACT.md`.

## Deployment routing

The public root route redirects to the private administrator sign-in at `/admin`.

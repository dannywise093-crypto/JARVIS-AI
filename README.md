# JARVIS-AI

A hybrid personal AI assistant for Danny: voice-first interaction, persistent memory, and permission-gated device automation.

## Project status

**Milestone 0.1 — Intelligence Core (starter scaffold).** This repository is being built incrementally. Device control is opt-in and limited to devices and accounts the operator owns or is authorized to manage.

## Principles

- Hybrid design: local-first capabilities with optional cloud services.
- Explicit consent for sensitive actions; no covert monitoring or unauthorized access.
- Never store API keys in source control. Configure secrets through environment variables.
- Human confirmation for consequential actions (sending messages, purchases, deleting files, changing security settings).
- No mind control: JARVIS is an assistant, not a system for influencing or controlling people.

## Initial architecture

- `jarvis/brain`: assistant identity and conversation orchestration.
- `jarvis/memory`: local SQLite conversation memory.
- `jarvis/security`: permission checks for tool execution.
- `jarvis/automation`: safe starter command registry.
- `jarvis/api`: FastAPI health and chat endpoints.
- `tests/`: automated tests.

## Quick start

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn jarvis.api.server:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/health` to check the service.

## Android / Termux

The first milestone can be developed and tested in Termux. Android device integration will be added as a separate, permission-based module; Android restricts background activity and access to other apps, so not every operation can be automated.

## Development

```bash
pip install -r requirements-dev.txt
pytest
```

See `docs/ROADMAP.md` for milestones.

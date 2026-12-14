# JARVIS Architecture — v0.4

## Runtime boundary
FastAPI is the local control-plane API. The brain currently contains a deterministic conversation engine and a deterministic task planner. These are working foundations, not claims of a trained general-purpose model.

## Request lifecycle
1. API validates the incoming request.
2. Brain interprets it and returns either a response or an inspectable task plan.
3. Memory persists conversation entries in SQLite.
4. Future adapters must register explicit capabilities and pass the security policy before acting.
5. Sensitive actions must display the exact operation and receive explicit user confirmation.

## Current endpoints
- `GET /health` — runtime health and version.
- `GET /capabilities` — available and planned capability inventory.
- `GET /memory/recent?limit=20` — recent local conversation records.
- `POST /chat` — basic conversation endpoint.
- `POST /tasks/plan` — produce a plan; never executes it.

## Android integration boundary\nThe server can validate a package against `JARVIS_ANDROID_ALLOWED_PACKAGES` and prepare a launch request only after explicit confirmation. It does not execute Android intents itself. A native companion must receive the request, show the package/action to the user, and invoke Android APIs through the operating system. The server should remain bound to localhost until authentication and pairing are implemented.\n\n## Next engineering milestones
- Add persistent task records and task lifecycle states.
- Add adapter interfaces with allowlists and permission checks.
- Add Android integration through an explicitly paired local companion.
- Add voice input/output as independent providers.
- Add optional cloud reasoning behind a provider interface; keep local operation available.

# Cloudflare Awareness Bridge

The `jarvis-ai-web` Worker serves the JARVIS dashboard and a read-only awareness API backed by the `JARVIS_AWARENESS` KV namespace.

## Routes
- `GET /health`: Cloudflare edge and source-sync state.
- `GET /system/awareness`: sanitized aggregate awareness snapshot.
- `GET /devices`: aggregate device count only; private inventory is not exposed.
- `GET /capabilities`: installed capability names from the last accepted snapshot.
- `POST /api/awareness/snapshot`: authenticated backend publishing endpoint.

The publishing endpoint requires the Worker secret `JARVIS_AWARENESS_INGEST_TOKEN` and an `Authorization: Bearer <token>` header. The secret is intentionally not embedded in the dashboard or source repository. Payloads are bounded to 16 KiB and reduced to aggregate counts before storage. Snapshots expire after 24 hours.

## Important deployment boundary
The Cloudflare edge and persistent KV store are deployed. The Python/FastAPI control plane is not deployed on Cloudflare and has not yet been connected to this publishing endpoint. Until that authenticated backend sync is configured, the dashboard correctly reports `awaiting_authenticated_backend_sync` and zero counts; it does not invent device, task, or capability activity.

The dashboard is read-only. This bridge does not execute device actions or grant access to paired devices.

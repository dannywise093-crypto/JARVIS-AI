"""JARVIS HTTP API and local control plane."""
import os
import asyncio
import time
import hashlib
import hashlib
import secrets
from pathlib import Path

from fastapi.responses import FileResponse, RedirectResponse
import hmac
import httpx

from fastapi import FastAPI, File, Header, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from jarvis.automation.executor import CapabilityRegistry
from jarvis.automation.awareness import SituationalAwareness
from jarvis.brain.engine import ConversationEngine
from jarvis.brain.intelligence import IntelligenceCore
from jarvis.brain.decision import DecisionEngine
from jarvis.brain.planner import TaskPlanner
from jarvis.memory.store import MemoryStore
from jarvis.memory.task_store import TaskStore
from jarvis.events.store import EventStore
from jarvis.events.bus import SystemEventBus
from jarvis.devices.android import AndroidAppRegistry
from jarvis.devices.registry import DeviceRegistry
from jarvis.devices.models import DeviceRecord
from jarvis.devices.pairing import PairingManager
from jarvis.security.permissions import is_action_allowed
from jarvis.voice.session import VoiceSessionManager
from jarvis.voice.pipeline import VoicePipeline, VoiceTurn
from jarvis.voice.providers import LocalSpeechProvider, OpenAISpeechProvider, ElevenLabsSpeechSynthesizer, VoiceProviderError
from jarvis.runtime.registry import RuntimeRegistry, SUPPORTED_PLATFORMS

app = FastAPI(title="JARVIS", version="0.5.0", docs_url=None, redoc_url=None, openapi_url=None,
              description="Modular, local-first personal assistant control plane")

ADMIN_SESSION_SECONDS = 8 * 60 * 60
_admin_login_attempts = {}

def _admin_password_configured() -> bool:
    return bool(os.getenv("JARVIS_ADMIN_PASSWORD", ""))

def _valid_admin_session(request) -> bool:
    cookie = request.cookies.get("jarvis_admin_session", "")
    secret = os.getenv("JARVIS_ADMIN_PASSWORD", "")
    try:
        issued_text, signature = cookie.split(".", 1)
        issued = int(issued_text)
    except (ValueError, AttributeError):
        return False
    now = int(time.time())
    if not secret or issued > now or now - issued > ADMIN_SESSION_SECONDS:
        return False
    expected = hmac.new(secret.encode(), issued_text.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature, expected)

@app.middleware("http")
async def require_api_key(request, call_next):
    path = request.url.path
    # Public endpoints expose only health and the login shell, never admin data.
    if path in {"/health", "/", "/admin", "/admin/login"}:
        response = await call_next(request)
    elif path == "/admin/logout" and request.method == "POST":
        response = await call_next(request)
    elif path == "/admin/session" and request.method == "GET":
        if not _valid_admin_session(request):
            return Response(status_code=401, content="Admin login required")
        response = await call_next(request)
    else:
        expected = os.getenv("JARVIS_API_TOKEN", "")
        supplied = request.headers.get("authorization", "")
        if not _valid_admin_session(request) and (not expected or not hmac.compare_digest(supplied, "Bearer " + expected)):
            return Response(status_code=401, content="Unauthorized")
        response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    return response

@app.get("/", include_in_schema=False)
def web_command_interface():
    """Send the root URL straight to the private administrator sign-in."""
    return RedirectResponse(url="/admin", status_code=307)

@app.get("/admin", include_in_schema=False)
def admin_interface():
    interface = Path(__file__).resolve().parents[2] / "web" / "admin.html"
    if not interface.is_file():
        raise HTTPException(status_code=404, detail="JARVIS admin interface is not installed")
    return FileResponse(interface, media_type="text/html")

@app.post("/admin/login")
async def admin_login(request: Request):
    if not _admin_password_configured():
        raise HTTPException(status_code=503, detail="Admin password is not configured on the server")
    ip = request.client.host if request.client else "unknown"
    now = time.time()
    attempts = [t for t in _admin_login_attempts.get(ip, []) if now - t < 300]
    if len(attempts) >= 8:
        raise HTTPException(status_code=429, detail="Too many login attempts. Try again later.")
    attempts.append(now)
    _admin_login_attempts[ip] = attempts
    try:
        body = await request.json()
        password = body.get("password", "")
    except Exception:
        password = ""
    expected = os.getenv("JARVIS_ADMIN_PASSWORD", "")
    valid = bool(expected) and isinstance(password, str) and hmac.compare_digest(password, expected)
    if not valid:
        raise HTTPException(status_code=401, detail="Incorrect admin password")
    _admin_login_attempts.pop(ip, None)
    issued = str(int(time.time()))
    signature = hmac.new(expected.encode(), issued.encode(), hashlib.sha256).hexdigest()
    response = Response(content='{"authenticated":true}', media_type="application/json")
    response.set_cookie("jarvis_admin_session", issued + "." + signature, max_age=ADMIN_SESSION_SECONDS,
                        httponly=True, secure=True, samesite="strict", path="/")
    return response

@app.get("/admin/session")
def admin_session():
    return {"authenticated": True, "role": "admin"}

@app.post("/admin/logout")
def admin_logout():
    response = Response(content='{"logged_out":true}', media_type="application/json")
    response.delete_cookie("jarvis_admin_session", path="/", secure=True, httponly=True, samesite="strict")
    return response
engine = ConversationEngine()
planner = TaskPlanner()
intelligence = IntelligenceCore(planner=planner)
# Keep all durable JARVIS state in one configurable SQLite database. On hosts
# with persistent storage, point JARVIS_DATABASE_PATH at the mounted disk.
database_path = os.getenv("JARVIS_DATABASE_PATH", "data/jarvis.sqlite3")
memory = MemoryStore(database_path)
tasks = TaskStore(database_path)
event_store = EventStore(database_path)
event_bus = SystemEventBus(event_store)
devices = DeviceRegistry(
    database_path=database_path,
    offline_after_seconds=int(os.getenv("JARVIS_DEVICE_OFFLINE_AFTER_SECONDS", "90")),
)
pairing = PairingManager(devices)
runtime_registry = RuntimeRegistry()
android_apps = AndroidAppRegistry(
    allowed_packages=os.getenv("JARVIS_ANDROID_ALLOWED_PACKAGES", "").split(",")
)
capabilities_registry = CapabilityRegistry()
capabilities_registry.register("system.status", lambda: "JARVIS control plane is online")
intelligence.decision_engine = DecisionEngine(capabilities_registry.available())
awareness = SituationalAwareness(devices, tasks, capabilities_registry, event_store)
voice_sessions = VoiceSessionManager()
voice_provider = (
    LocalSpeechProvider()
    if os.getenv("JARVIS_VOICE_PROVIDER", "disabled").strip().casefold() == "local"
    else OpenAISpeechProvider()
)
voice_synthesizer = ElevenLabsSpeechSynthesizer()
voice_pipeline = (
    VoicePipeline(voice_sessions, voice_provider, voice_synthesizer, engine.respond)
    if voice_provider.configured and voice_synthesizer.configured else None
)


async def _publish_awareness_snapshot() -> None:
    """Publish only aggregate operational counts; never device names or user content."""
    sync_url = os.getenv("JARVIS_AWARENESS_SYNC_URL", "")
    sync_token = os.getenv("JARVIS_AWARENESS_SYNC_TOKEN", "")
    if not sync_url or not sync_token:
        return
    snapshot = awareness.snapshot(task_limit=20)
    payload = {
        "devices": {
            "total": snapshot["devices"]["total"],
            "online": snapshot["devices"]["online"],
            "offline": snapshot["devices"]["offline"],
        },
        "tasks": {
            "recent_count": snapshot["tasks"]["recent_count"],
            "by_status": snapshot["tasks"]["by_status"],
            "active_count": len(snapshot["tasks"].get("active", [])),
        },
        "events": {"recent_count": snapshot["events"]["recent_count"]},
        "capabilities": {"installed": snapshot["capabilities"]["installed"]},
    }
    async with httpx.AsyncClient(timeout=8.0) as client:
        response = await client.post(
            sync_url, json=payload,
            headers={"Authorization": "Bearer " + sync_token},
        )
        response.raise_for_status()


async def _awareness_sync_loop() -> None:
    """Keep Cloudflare's read-only awareness snapshot fresh without manual requests."""
    while True:
        try:
            await _publish_awareness_snapshot()
        except (httpx.HTTPError, ValueError, KeyError):
            # Do not expose credentials or interrupt the API if the edge is unavailable.
            pass
        await asyncio.sleep(60)


@app.on_event("startup")
async def start_awareness_sync() -> None:
    app.state.awareness_sync_task = asyncio.create_task(_awareness_sync_loop())


@app.on_event("shutdown")
async def stop_awareness_sync() -> None:
    task = getattr(app.state, "awareness_sync_task", None)
    if task is not None:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    assistant: str
    reply: str


class PlanRequest(BaseModel):
    goal: str = Field(min_length=1, max_length=2000)


class ExecuteStepRequest(BaseModel):
    step_id: str = Field(min_length=1, max_length=100)
    confirmed: bool = False


class ActionRequest(BaseModel):
    confirmed: bool = False


class PairingRequest(BaseModel):
    device_id: str = Field(min_length=3, max_length=128)
    name: str = Field(min_length=1, max_length=100)
    platform: str = Field(min_length=2, max_length=20)
    adapter: str = Field(min_length=2, max_length=80)
    capabilities: list[str] = Field(default_factory=list, max_length=40)


class PairingApproval(BaseModel):
    request_id: str = Field(min_length=10, max_length=100)
    verification_code: str = Field(pattern=r"^\d{6}$")


class AndroidLaunchRequest(BaseModel):
    package_name: str = Field(min_length=3, max_length=255)
    confirmed: bool = False


@app.post("/pairing/request", status_code=201)
def request_device_pairing(request: PairingRequest) -> dict:
    try:
        candidate = DeviceRecord(device_id=request.device_id, name=request.name,
                                 platform=request.platform, adapter=request.adapter,
                                 paired=False, capabilities=tuple(request.capabilities))
        return pairing.request(candidate)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/pairing/pending/{request_id}")
def get_pending_pairing(request_id: str, x_jarvis_owner_token: str = Header(default="")) -> dict:
    """Separate owner-secret review endpoint; pairing codes are never returned to agents."""
    owner_token = os.getenv("JARVIS_PAIRING_OWNER_TOKEN", "")
    if not owner_token or not hmac.compare_digest(x_jarvis_owner_token, owner_token):
        raise HTTPException(status_code=403, detail="Trusted owner approval credential required")
    try:
        return pairing.owner_details(request_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/pairing/approve")
def approve_device_pairing(request: PairingApproval, x_jarvis_owner_token: str = Header(default="")) -> dict:
    owner_token = os.getenv("JARVIS_PAIRING_OWNER_TOKEN", "")
    if not owner_token or not hmac.compare_digest(x_jarvis_owner_token, owner_token):
        raise HTTPException(status_code=403, detail="Trusted owner approval credential required")
    try:
        approved = pairing.approve(request.request_id, request.verification_code)
        event_bus.publish("device.paired", "pairing", {
            "device_id": approved["device"]["device_id"],
            "platform": approved["device"]["platform"],
        })
        return approved
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/devices")
def list_devices() -> dict:
    return {"devices": devices.list_devices(), "count": len(devices.list_devices()),
            "discovery": "explicit_pairing_only"}


@app.post("/devices/{device_id}/heartbeat")
def device_heartbeat(device_id: str, x_jarvis_device_token: str = Header(default="")) -> dict:
    if not pairing.authenticate(device_id, x_jarvis_device_token):
        raise HTTPException(status_code=401, detail="Valid paired-device token required")
    try:
        previous = devices.get(device_id)
        current = devices.heartbeat(device_id)
        if previous and previous.get("connection_status") != "online":
            event_bus.publish("device.connected", "device_registry", {
                "device_id": device_id, "platform": current["platform"],
            })
        return current
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/devices/{device_id}")
def get_device(device_id: str) -> dict:
    device = devices.get(device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Paired device not found")
    return device


@app.delete("/devices/{device_id}")
def revoke_device(device_id: str) -> dict:
    """Owner-authenticated revocation; device credentials stop working immediately."""
    if not pairing.revoke(device_id):
        raise HTTPException(status_code=404, detail="Paired device not found")
    event_bus.publish("device.revoked", "device_registry", {"device_id": device_id})
    return {"device_id": device_id, "revoked": True, "credentials_valid": False}


@app.get("/android/apps")
def android_app_allowlist() -> dict:
    return {"allowed_packages": android_apps.available(),
            "execution": "not_available_in_server",
            "note": "The Android companion must perform launches after showing the user the request."}


@app.post("/android/launch/prepare")
def prepare_android_launch(request: AndroidLaunchRequest) -> dict:
    if not request.confirmed:
        raise HTTPException(status_code=403, detail="Explicit user confirmation is required")
    try:
        return android_apps.prepare_launch(request.package_name)
    except KeyError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/system/awareness")
def system_awareness(task_limit: int = 20) -> dict:
    """Return read-only awareness and publish a privacy-minimized aggregate to Cloudflare."""
    snapshot = awareness.snapshot(task_limit=max(1, min(task_limit, 100)))
    sync_url = os.getenv("JARVIS_AWARENESS_SYNC_URL", "")
    sync_token = os.getenv("JARVIS_AWARENESS_SYNC_TOKEN", "")
    if sync_url and sync_token:
        payload = {
            "devices": {
                "total": snapshot["devices"]["total"],
                "online": snapshot["devices"]["online"],
                "offline": snapshot["devices"]["offline"],
            },
            "tasks": {
                "recent_count": snapshot["tasks"]["recent_count"],
                "by_status": snapshot["tasks"]["by_status"],
                "active_count": sum(1 for item in snapshot["tasks"].get("active", [])),
            },
            "events": {"recent_count": snapshot["events"]["recent_count"]},
            "capabilities": {"installed": snapshot["capabilities"]["installed"]},
        }
        try:
            response = httpx.post(
                sync_url, json=payload,
                headers={"Authorization": "Bearer " + sync_token},
                timeout=4.0,
            )
            response.raise_for_status()
            snapshot["cloudflare_sync"] = "connected"
        except (httpx.HTTPError, ValueError):
            snapshot["cloudflare_sync"] = "failed"
    else:
        snapshot["cloudflare_sync"] = "not_configured"
    return snapshot


@app.get("/events")
def recent_system_events(limit: int = 50) -> dict:
    """Return the durable, newest-first system event timeline."""
    return {"events": event_store.recent(limit)}


@app.get("/runtime/platforms")
def runtime_platforms() -> dict:
    """Return the cross-platform target matrix without claiming uninstalled agents exist."""
    installed = runtime_registry.inventory()
    return {
        "mode": "central_control_plane",
        "platforms": installed,
        "supported_count": len(SUPPORTED_PLATFORMS),
        "installed_count": sum(1 for item in installed if item["installed"]),
        "execution_ready": False,
        "note": "A platform becomes operational only after its authenticated device agent and adapter are installed and verified.",
    }


@app.get("/runtime/status")
def runtime_status() -> dict:
    """Report central service state separately from remote device-agent availability."""
    installed = runtime_registry.inventory()
    return {
        "control_plane": "online",
        "device_agents": "not_connected" if not any(x["installed"] for x in installed) else "adapters_registered",
        "platforms_installed": [x["platform"] for x in installed if x["installed"]],
        "platforms_pending": [x["platform"] for x in installed if not x["installed"]],
        "remote_execution": "disabled_until_authenticated_adapters_are_installed",
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "online", "assistant": "JARVIS", "owner": "Danny", "version": "0.5.0"}


@app.get("/capabilities")
def capabilities() -> dict:
    return {"installed_adapters": capabilities_registry.available(),
            "available": ["device.pairing.request", "device.pairing.approve", "device.registry.read", "device.authenticated.heartbeat", "chat.basic", "memory.write", "memory.read", "task.plan", "task.store"],
            "planned_adapters": ["android.control", "windows.control", "linux.control", "network.transport", "hardware.adapters", "voice.input", "voice.output", "device.apps.list", "device.apps.open"],
            "android_bridge": "launch requests are prepared only; a paired Android companion must display and carry out the request",
            "safety": "Only installed adapters execute. Sensitive actions require explicit confirmation."}


@app.post("/actions/{capability}")
def execute_action(capability: str, request: ActionRequest) -> dict:
    if not is_action_allowed(capability, confirmed=request.confirmed):
        raise HTTPException(status_code=403, detail="Action denied by security policy")
    try:
        result = capabilities_registry.execute(capability)
    except KeyError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    return {"capability": result.capability, "status": result.status, "output": result.output}


@app.get("/memory/recent")
def recent_memory(limit: int = 20) -> dict:
    return {"entries": memory.recent(limit)}


@app.post("/tasks/plan")
def create_plan(request: PlanRequest) -> dict:
    try:
        return planner.plan(request.goal).to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/tasks", status_code=201)
def create_task(request: PlanRequest) -> dict:
    try:
        plan = planner.plan(request.goal).to_dict()
        task = tasks.create(request.goal.strip(), plan)
        event_bus.publish("task.created", "task_store", {
            "task_id": task["id"], "goal": task["goal"], "status": task["status"],
        })
        return task
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/tasks")
def list_recent_tasks(limit: int = 20) -> dict:
    """Return recent persisted task plans and outcomes for the authenticated admin console."""
    return {"tasks": tasks.list_recent(limit)}


@app.get("/tasks/{task_id}")
def get_task(task_id: str) -> dict:
    task = tasks.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.post("/tasks/{task_id}/execute")
def execute_task_step(task_id: str, request: ExecuteStepRequest) -> dict:
    task = tasks.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if task["status"] in {"completed", "failed"}:
        raise HTTPException(status_code=409, detail="Task is already finished")
    step = next((item for item in task["plan"]["steps"] if item["id"] == request.step_id), None)
    if step is None:
        raise HTTPException(status_code=404, detail="Step not found in this task")
    capability = step["capability"]
    if not is_action_allowed(capability, confirmed=request.confirmed):
        tasks.set_status(task_id, "blocked", {"reason": "Permission policy denied this capability"})
        event_bus.publish("task.blocked", "task_store", {"task_id": task_id, "reason": "permission_denied"})
        raise HTTPException(status_code=403, detail="Action denied by security policy")
    try:
        result = capabilities_registry.execute(capability)
    except KeyError as exc:
        tasks.set_status(task_id, "blocked", {"reason": "capability_unavailable"})
        event_bus.publish("task.blocked", "task_store", {"task_id": task_id, "reason": "capability_unavailable"})
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    tasks.set_status(task_id, "completed", {"capability": result.capability,
                                             "status": result.status, "output": result.output})
    event_bus.publish("task.completed", "task_store", {
        "task_id": task_id, "capability": result.capability,
    })
    return tasks.get(task_id)


@app.post("/intelligence/understand")
def understand_instruction(request: ChatRequest) -> dict:
    try:
        result = intelligence.understand(request.message)
        memory.add("user", request.message)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    memory.add("user", request.message)
    reply = engine.respond(request.message)
    memory.add("assistant", reply)
    return ChatResponse(assistant="JARVIS", reply=reply)


class VoiceSessionRequest(BaseModel):
    device_id: str = Field(min_length=3, max_length=128)


@app.get("/voice/status")
def voice_status() -> dict:
    return {
        "conversation_mode": "voice_only",
        "provider_configured": bool(voice_provider.configured and voice_synthesizer.configured),
        "speech_recognition": "ready" if voice_provider.configured else "not_configured",
        "speech_synthesis": "elevenlabs_flash_ready" if voice_synthesizer.configured else "elevenlabs_credentials_or_voice_id_missing",
        "speech_synthesis_provider": "ElevenLabs",
        "speech_synthesis_model": "ElevenLabs default (model_id omitted)",
        "selected_voice_configured": bool(voice_synthesizer.voice_id),
        "transport": "bounded_audio_clips",
        "streaming": "not_implemented",
        "browser_voice_fallback": False,
    }


class VoiceSpeakRequest(BaseModel):
    text: str


@app.post("/voice/speak")
def voice_speak(request: VoiceSpeakRequest) -> Response:
    """Synthesize JARVIS speech using the configured ElevenLabs voice only."""
    text = request.text.strip()
    if not text or len(text) > 5000:
        raise HTTPException(status_code=422, detail="Speech text must contain 1–5000 characters")
    if not voice_synthesizer.configured:
        raise HTTPException(status_code=503, detail="ElevenLabs API key and voice ID are not configured")
    try:
        audio = voice_synthesizer.synthesize(text)
    except VoiceProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return Response(content=audio, media_type="audio/mpeg",
                    headers={"Cache-Control": "no-store", "X-JARVIS-Voice-Provider": "ElevenLabs"})


@app.post("/voice/sessions", status_code=201)
def create_voice_session(request: VoiceSessionRequest, x_jarvis_device_token: str = Header(default="")) -> dict:
    device = devices.get(request.device_id)
    if device is None or not pairing.authenticate(request.device_id, x_jarvis_device_token):
        raise HTTPException(status_code=401, detail="An authenticated paired device is required")
    return voice_sessions.start(request.device_id)


@app.post("/voice/sessions/{session_id}/pause")
def pause_voice_session(session_id: str, x_jarvis_device_token: str = Header(default="")) -> dict:
    session = voice_sessions.get(session_id)
    if session is None: raise HTTPException(status_code=404, detail="Voice session not found")
    if not pairing.authenticate(session["device_id"], x_jarvis_device_token): raise HTTPException(status_code=401, detail="Valid paired-device token required")
    try: return voice_sessions.pause(session_id)
    except ValueError as exc: raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/voice/sessions/{session_id}/resume")
def resume_voice_session(session_id: str, x_jarvis_device_token: str = Header(default="")) -> dict:
    session = voice_sessions.get(session_id)
    if session is None: raise HTTPException(status_code=404, detail="Voice session not found")
    if not pairing.authenticate(session["device_id"], x_jarvis_device_token): raise HTTPException(status_code=401, detail="Valid paired-device token required")
    try: return voice_sessions.resume(session_id)
    except ValueError as exc: raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.delete("/voice/sessions/{session_id}")
def close_voice_session(session_id: str, x_jarvis_device_token: str = Header(default="")) -> dict:
    session = voice_sessions.get(session_id)
    if session is None: raise HTTPException(status_code=404, detail="Voice session not found")
    if not pairing.authenticate(session["device_id"], x_jarvis_device_token): raise HTTPException(status_code=401, detail="Valid paired-device token required")
    return voice_sessions.close(session_id)


@app.post("/voice/turns/{session_id}")
async def process_voice_turn(session_id: str, audio: UploadFile = File(...), x_jarvis_device_token: str = Header(default="")) -> Response:
    session = voice_sessions.get(session_id)
    if session is None: raise HTTPException(status_code=404, detail="Voice session not found")
    if not pairing.authenticate(session["device_id"], x_jarvis_device_token): raise HTTPException(status_code=401, detail="Valid paired-device token required")
    if voice_pipeline is None: raise HTTPException(status_code=503, detail="Configure a local speech provider or an explicitly approved hosted provider")
    content_type = (audio.content_type or "").split(";")[0].strip().lower()
    if content_type not in {"audio/wav", "audio/webm", "audio/ogg", "audio/mpeg", "audio/3gpp"}: raise HTTPException(status_code=415, detail="Unsupported audio content type")
    audio_bytes = await audio.read(8 * 1024 * 1024 + 1)
    if len(audio_bytes) > 8 * 1024 * 1024: raise HTTPException(status_code=413, detail="Audio input exceeds the 8 MiB limit")
    try:
        reply = voice_pipeline.process(VoiceTurn(session_id, audio_bytes, content_type))
    except KeyError as exc: raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc: raise HTTPException(status_code=422, detail=str(exc)) from exc
    except VoiceProviderError as exc: raise HTTPException(status_code=502, detail=str(exc)) from exc
    finally: await audio.close()
    return Response(content=reply.audio, media_type=reply.content_type, headers={"Cache-Control": "no-store", "X-JARVIS-Conversation-Mode": "voice_only"})

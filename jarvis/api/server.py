"""JARVIS HTTP API and local control plane."""
import os
from pathlib import Path

from fastapi.responses import FileResponse

from fastapi import FastAPI, Header, HTTPException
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

app = FastAPI(title="JARVIS", version="0.5.0",
              description="Modular, local-first personal assistant control plane")


@app.get("/", include_in_schema=False)
def web_command_interface():
    """Serve the responsive browser command interface."""
    interface = Path(__file__).resolve().parents[2] / "web" / "index.html"
    if not interface.is_file():
        raise HTTPException(status_code=404, detail="JARVIS web interface is not installed")
    return FileResponse(interface, media_type="text/html")
engine = ConversationEngine()
planner = TaskPlanner()
intelligence = IntelligenceCore(planner=planner)
memory = MemoryStore()
tasks = TaskStore()
event_store = EventStore()
event_bus = SystemEventBus(event_store)
devices = DeviceRegistry(
    database_path=os.getenv("JARVIS_DEVICE_DB_PATH", "data/devices.sqlite3"),
    offline_after_seconds=int(os.getenv("JARVIS_DEVICE_OFFLINE_AFTER_SECONDS", "90")),
)
pairing = PairingManager(devices)
android_apps = AndroidAppRegistry(
    allowed_packages=os.getenv("JARVIS_ANDROID_ALLOWED_PACKAGES", "").split(",")
)
capabilities_registry = CapabilityRegistry()
capabilities_registry.register("system.status", lambda: "JARVIS control plane is online")
intelligence.decision_engine = DecisionEngine(capabilities_registry.available())
awareness = SituationalAwareness(devices, tasks, capabilities_registry, event_store)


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


@app.post("/pairing/approve")
def approve_device_pairing(request: PairingApproval) -> dict:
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
    """Return a bounded, read-only view of JARVIS system state."""
    return awareness.snapshot(task_limit=task_limit)


@app.get("/events")
def recent_system_events(limit: int = 50) -> dict:
    """Return the durable, newest-first system event timeline."""
    return {"events": event_store.recent(limit)}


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

"""JARVIS HTTP API and local control plane."""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from jarvis.automation.executor import CapabilityRegistry
from jarvis.brain.engine import ConversationEngine
from jarvis.brain.planner import TaskPlanner
from jarvis.memory.store import MemoryStore
from jarvis.memory.task_store import TaskStore
from jarvis.security.permissions import is_action_allowed

app = FastAPI(title="JARVIS", version="0.3.0",
              description="Danny's modular, local-first personal assistant control plane")
engine = ConversationEngine()
planner = TaskPlanner()
memory = MemoryStore()
tasks = TaskStore()
capabilities_registry = CapabilityRegistry()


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


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "online", "assistant": "JARVIS", "owner": "Danny", "version": "0.3.0"}


@app.get("/capabilities")
def capabilities() -> dict:
    return {"installed_adapters": capabilities_registry.available(),
            "available": ["chat.basic", "memory.write", "memory.read", "task.plan", "task.store"],
            "planned_adapters": ["voice.input", "voice.output", "device.apps.list", "device.apps.open"],
            "safety": "Only installed adapters execute. Sensitive actions require explicit confirmation."}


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
        return tasks.create(request.goal.strip(), plan)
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
    if capability in {"task.prepare", "user.review", "security.confirm"} and not request.confirmed:
        tasks.set_status(task_id, "blocked", {"reason": "Explicit confirmation required"})
        raise HTTPException(status_code=403, detail="Explicit confirmation required")
    if not is_action_allowed(capability, confirmed=request.confirmed):
        raise HTTPException(status_code=403, detail="Action denied by security policy")
    try:
        result = capabilities_registry.execute(capability)
    except KeyError as exc:
        tasks.set_status(task_id, "blocked", {"reason": str(exc)})
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    tasks.set_status(task_id, "completed", {"capability": result.capability,
                                             "status": result.status, "output": result.output})
    return tasks.get(task_id)


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    memory.add("user", request.message)
    reply = engine.respond(request.message)
    memory.add("assistant", reply)
    return ChatResponse(assistant="JARVIS", reply=reply)

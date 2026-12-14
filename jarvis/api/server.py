"""JARVIS HTTP API and local control plane."""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from jarvis.brain.engine import ConversationEngine
from jarvis.brain.planner import TaskPlanner
from jarvis.memory.store import MemoryStore

app = FastAPI(
    title="JARVIS",
    version="0.2.0",
    description="Danny's modular, local-first personal assistant control plane",
)
engine = ConversationEngine()
planner = TaskPlanner()
memory = MemoryStore()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    assistant: str
    reply: str


class PlanRequest(BaseModel):
    goal: str = Field(min_length=1, max_length=2000)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "online", "assistant": "JARVIS", "owner": "Danny", "version": "0.2.0"}


@app.get("/capabilities")
def capabilities() -> dict:
    return {
        "available": ["chat.basic", "memory.write", "memory.read", "task.plan"],
        "planned_adapters": ["voice.input", "voice.output", "device.apps.list", "device.apps.open"],
        "safety": "Plans do not execute device actions; sensitive operations require explicit confirmation.",
    }


@app.get("/memory/recent")
def recent_memory(limit: int = 20) -> dict:
    return {"entries": memory.recent(limit)}


@app.post("/tasks/plan")
def create_plan(request: PlanRequest) -> dict:
    try:
        return planner.plan(request.goal).to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    memory.add("user", request.message)
    reply = engine.respond(request.message)
    memory.add("assistant", reply)
    return ChatResponse(assistant="JARVIS", reply=reply)

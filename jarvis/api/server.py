"""JARVIS HTTP API."""

from fastapi import FastAPI
from pydantic import BaseModel, Field

from jarvis.brain.engine import ConversationEngine
from jarvis.memory.store import MemoryStore

app = FastAPI(title="JARVIS", version="0.1.0", description="Danny's personal AI assistant")
engine = ConversationEngine()
memory = MemoryStore()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    assistant: str
    reply: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "online", "assistant": "JARVIS", "owner": "Danny"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    memory.add("user", request.message)
    reply = engine.respond(request.message)
    memory.add("assistant", reply)
    return ChatResponse(assistant="JARVIS", reply=reply)

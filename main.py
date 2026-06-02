"""FastAPI entrypoint: a single streaming /chat endpoint + health check."""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agent import run_chat
from config import settings

app = FastAPI(title="Site Search Chatbot")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


class Message(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]


@app.get("/health")
def health() -> dict[str, Any]:
    return {"ok": True, "model": settings.MODEL, "key_set": bool(settings.OPENAI_API_KEY)}


@app.post("/chat")
def chat(req: ChatRequest) -> StreamingResponse:
    history = [{"role": m.role, "content": m.content} for m in req.messages]
    return StreamingResponse(
        run_chat(history),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

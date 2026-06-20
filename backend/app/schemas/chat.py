"""API contracts for the chatbot (runs the agent ReAct loop)."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from backend.app.schemas.documents import Artifact


class ChatRequest(BaseModel):
    message: str
    advisor_id: str | None = None
    client_id: str | None = None
    session_id: str | None = None
    tool_mode: str = "native"          # "native" | "prompted"
    max_steps: int = 10


class ChatEvent(BaseModel):
    type: str                          # think | act | result | gate | error | done
    payload: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    status: str
    answer: str = ""
    summary: str = ""
    session_id: str = ""
    history_path: str = ""
    events: list[ChatEvent] = Field(default_factory=list)
    artifacts: list[Artifact] = Field(default_factory=list)

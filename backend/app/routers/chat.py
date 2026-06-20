"""Chat route — runs the agent ReAct loop and returns the answer + tool events.

This is the conversational surface. Tool events (think/act/result) are collected
via the loop's ``emit`` channel so the frontend can render the reasoning trace.
Document generation lives in /documents/generate; the frontend can call it when
the advisor asks for a doc, and render the returned Artifact in the canvas.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from agent.data.seed import get_store
from agent.deps import AgentDeps
from agent.loop import ReActAgent
from backend.app.config import get_settings
from backend.app.schemas.chat import ChatEvent, ChatRequest, ChatResponse
from backend.app.services.documents import build_llm

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    settings = get_settings()
    if not settings.gemini_configured:
        raise HTTPException(503, "Gemini not configured (set GEMINI_API_KEY).")

    advisor_id = req.advisor_id or settings.default_advisor_id
    client_id = req.client_id or settings.default_client_id
    deps = AgentDeps(
        store=get_store(),
        llm=build_llm(settings),
        advisor_id=advisor_id,
        client_id=client_id,
        session_id=req.session_id,
    )

    events: list[ChatEvent] = []

    def emit(ev: dict) -> None:
        etype = ev.pop("type", "event")
        events.append(ChatEvent(type=etype, payload=ev))

    agent = ReActAgent(
        deps.llm, deps,
        tool_mode=req.tool_mode,
        approve=lambda name, args: True,  # POC: auto-approve gated writes
        verbose=False,
        emit=emit,
    )
    try:
        result = agent.run(req.message, max_steps=req.max_steps)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"Agent run failed: {exc}") from exc

    return ChatResponse(
        status=result.get("status", "unknown"),
        answer=result.get("answer", ""),
        summary=result.get("summary", ""),
        session_id=result.get("session_id", ""),
        history_path=result.get("history_path", ""),
        events=events,
    )

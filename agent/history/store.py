"""Persist agent runs as JSON under ``fintech/history/`` for demo replay."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

_DEFAULT_HISTORY_DIR = Path(__file__).resolve().parent.parent.parent / "history"


def _history_root() -> Path:
    raw = os.getenv("HISTORY_DIR", "").strip()
    return Path(raw) if raw else _DEFAULT_HISTORY_DIR


def short_term_turn_limit() -> int:
    """Max prior user/assistant turns injected into Layer 1 short-term memory."""
    raw = os.getenv("SHORT_TERM_TURN_LIMIT") or os.getenv("HISTORY_TURN_LIMIT") or "10"
    try:
        return max(0, int(raw))
    except ValueError:
        return 10


def turn_limit() -> int:
    """Alias for short_term_turn_limit (env: HISTORY_TURN_LIMIT)."""
    return short_term_turn_limit()


def ensure_history_dir() -> Path:
    root = _history_root()
    root.mkdir(parents=True, exist_ok=True)
    return root


def new_session_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + f"_{uuid4().hex[:8]}"


@dataclass(frozen=True)
class DialogueTurn:
    role: str  # "user" | "assistant"
    content: str


def is_advisor_request(content: str) -> bool:
    return content.startswith("Advisor request:")


def is_session_context(content: str) -> bool:
    return content.startswith("# SESSION CONTEXT")


def is_tool_protocol(content: str) -> bool:
    return content.startswith("## TOOL CALL PROTOCOL")


def is_prompted_tool_result(content: str) -> bool:
    return content.startswith("TOOL_RESULT ")


def filter_messages_for_history(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Strip system prompt and per-step Layer-2 injections from the ReAct trace."""
    kept: list[dict[str, Any]] = []
    for msg in messages:
        role = msg.get("role", "")
        content = msg.get("content") or ""
        if role == "system":
            continue
        if role == "user" and (
            is_session_context(content)
            or is_tool_protocol(content)
            or is_prompted_tool_result(content)
        ):
            continue
        entry: dict[str, Any] = {"role": role, "content": content}
        if role == "tool":
            entry["tool_call_id"] = msg.get("tool_call_id", "")
        if role == "assistant" and msg.get("tool_calls"):
            entry["tool_calls"] = msg["tool_calls"]
        kept.append(entry)
    return kept


def extract_dialogue_turns(messages: list[dict[str, Any]]) -> list[DialogueTurn]:
    """Pull advisor/assistant turns from a filtered or full ReAct message trace."""
    turns: list[DialogueTurn] = []
    for msg in messages:
        role = msg.get("role", "")
        content = (msg.get("content") or "").strip()
        if not content:
            continue
        if role == "user" and is_session_context(content):
            continue
        if role == "user" and is_advisor_request(content):
            turns.append(DialogueTurn(role="user", content=content))
        elif role == "assistant" and content:
            turns.append(DialogueTurn(role="assistant", content=content))
    return turns


def pair_dialogue_turns(turns: list[DialogueTurn]) -> list[dict[str, str]]:
    """Group flat user/assistant turns into advisor↔assistant pairs."""
    pairs: list[dict[str, str]] = []
    pending_user: str | None = None
    pending_assistant_parts: list[str] = []

    def flush() -> None:
        nonlocal pending_user, pending_assistant_parts
        if pending_user is None:
            return
        pairs.append({
            "user": pending_user,
            "assistant": "\n".join(pending_assistant_parts).strip(),
        })
        pending_user = None
        pending_assistant_parts = []

    for turn in turns:
        if turn.role == "user":
            flush()
            pending_user = turn.content.removeprefix("Advisor request:").strip()
        elif turn.role == "assistant" and pending_user is not None:
            pending_assistant_parts.append(turn.content)
    flush()
    return pairs


def _task_from_messages(messages: list[dict[str, Any]]) -> str:
    for msg in messages:
        content = (msg.get("content") or "").strip()
        if msg.get("role") == "user" and is_advisor_request(content):
            return content.removeprefix("Advisor request:").strip()
    return ""


def load_recent_turns(
    advisor_id: str,
    client_id: str,
    *,
    exclude_session_id: str | None = None,
    limit: int | None = None,
) -> list[DialogueTurn]:
    """Load the last *limit* dialogue turns from prior saved runs."""
    limit = short_term_turn_limit() if limit is None else max(0, limit)
    if limit <= 0:
        return []

    advisor_dir = _history_root() / advisor_id
    if not advisor_dir.is_dir():
        return []

    files = sorted(advisor_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    collected: list[DialogueTurn] = []

    for path in files:
        if len(collected) >= limit:
            break
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if record.get("client_id") != client_id:
            continue
        session_key = record.get("id") or record.get("session_id")
        if exclude_session_id and session_key == exclude_session_id:
            continue
        turns = extract_dialogue_turns(record.get("messages") or [])
        for turn in reversed(turns):
            collected.insert(0, turn)
            if len(collected) >= limit:
                break

    return collected[-limit:]


def load_recent_turn_pairs(
    advisor_id: str,
    client_id: str,
    *,
    exclude_session_id: str | None = None,
    limit: int | None = None,
) -> list[dict[str, str]]:
    """Last N advisor↔assistant pairs for Layer 1 short-term memory."""
    n = short_term_turn_limit() if limit is None else max(0, limit)
    if n <= 0:
        return []

    advisor_dir = _history_root() / advisor_id
    if not advisor_dir.is_dir():
        return []

    files = sorted(advisor_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    collected: list[dict[str, str]] = []

    for path in files:
        if len(collected) >= n:
            break
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if record.get("client_id") != client_id:
            continue
        session_key = record.get("id") or record.get("session_id")
        if exclude_session_id and session_key == exclude_session_id:
            continue
        session_pairs = pair_dialogue_turns(extract_dialogue_turns(record.get("messages") or []))
        for pair in reversed(session_pairs):
            collected.insert(0, pair)
            if len(collected) >= n:
                break

    return collected[-n:]


def save_conversation(
    *,
    advisor_id: str,
    client_id: str,
    task: str,
    messages: list[dict[str, Any]],
    status: str,
    result: dict[str, Any] | None = None,
    model: str | None = None,
    provider: str | None = None,
    started_at: datetime | None = None,
    run_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> Path:
    """Write one conversation run JSON and return its path."""
    started = started_at or datetime.now(timezone.utc)
    ended = datetime.now(timezone.utc)
    run_id = run_id or new_session_id()
    filtered = filter_messages_for_history(messages)

    record: dict[str, Any] = {
        "id": run_id,
        "session_id": run_id,
        "advisor_id": advisor_id,
        "client_id": client_id,
        "task": task,
        "started_at": started.isoformat(),
        "ended_at": ended.isoformat(),
        "updated_at": ended.isoformat(),
        "status": status,
        "model": model,
        "provider": provider,
        "result": result or {},
        "metadata": metadata or {},
        "messages": filtered,
    }

    out_dir = _history_root() / advisor_id
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{run_id}.json"
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    return path


def save_run(
    *,
    session_id: str,
    advisor_id: str,
    client_id: str,
    messages: list[dict[str, Any]],
    metadata: dict[str, Any],
    model: str | None = None,
    provider: str | None = None,
    task: str | None = None,
) -> Path:
    """Persist a completed ReAct run (orchestrator helper)."""
    return save_conversation(
        advisor_id=advisor_id,
        client_id=client_id,
        task=task or metadata.get("task") or _task_from_messages(messages),
        messages=messages,
        status=str(metadata.get("status", "unknown")),
        result=metadata,
        metadata=metadata,
        model=model,
        provider=provider,
        run_id=session_id,
    )

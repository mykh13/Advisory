"""Longitudinal client memory (agents.md §2, EXECUTION.md §5).

``search`` reads the accumulated client summary; ``update`` merges new facts from
a conversation into the persistent summary (not a per-meeting note). The merge is
LLM-assisted when available, with a deterministic append fallback. ``update`` is
the one persistent write the agent performs autonomously, so it's gated by the
human-in-the-loop approval callback in the registry.
"""
from __future__ import annotations

from typing import Any

from agent.data.seed import ClientMemory
from agent.deps import AgentDeps


def search(deps: AgentDeps, client_id: str | None = None) -> dict[str, Any]:
    """Read longitudinal memory for a client."""
    cid = client_id or deps.client_id
    mem = deps.store.get_client_memory(cid)
    if mem is None:
        return {"client_id": cid, "found": False}
    return {
        "client_id": cid,
        "found": True,
        "name": mem.name,
        "summary": mem.summary,
        "facts": list(mem.facts),
        "promised_follow_ups": list(mem.promised_follow_ups),
        "session_count": mem.session_count,
        "last_meeting": mem.last_meeting,
    }


def update(
    deps: AgentDeps,
    client_id: str | None = None,
    new_facts: list[str] | None = None,
    text: str | None = None,
) -> dict[str, Any]:
    """Merge new facts / conversation content into the client's memory."""
    cid = client_id or deps.client_id
    mem = deps.store.get_client_memory(cid)
    if mem is None:
        mem = ClientMemory(client_id=cid, name=cid)

    source = text or (deps.conversation.transcript() if deps.conversation else "")
    facts = list(new_facts or [])
    if not facts and source:
        facts = _facts_from_text(deps, source)

    before = set(mem.facts)
    added = [f for f in facts if f not in before]
    mem.facts.extend(added)
    mem.session_count += 1
    if deps.conversation is not None:
        mem.last_meeting = deps.conversation.occurred_at.date().isoformat()

    mem.summary = _merge_summary(deps, mem, added, source)
    deps.store.save_client_memory(mem)
    return {
        "client_id": cid,
        "added_facts": added,
        "summary": mem.summary,
        "session_count": mem.session_count,
    }


def _facts_from_text(deps: AgentDeps, text: str) -> list[str]:
    if deps.llm is None:
        return []
    from agent.llm import LLMError, _extract_json_object

    messages = [
        {"role": "system", "content": (
            "Extract durable client facts from this meeting (life events, business "
            "changes, family, promises). Return ONLY {\"facts\": [\"...\"]}. "
            "Short factual statements, no advice."
        )},
        {"role": "user", "content": text},
    ]
    try:
        data = _extract_json_object(deps.llm.create(messages).content) or {}
        facts = data.get("facts")
        return [str(f) for f in facts] if isinstance(facts, list) else []
    except LLMError:
        return []


def _merge_summary(deps: AgentDeps, mem: ClientMemory, added: list[str], source: str) -> str:
    if deps.llm is None or not (added or source):
        return mem.summary
    from agent.llm import LLMError

    messages = [
        {"role": "system", "content": (
            "Update a longitudinal client summary. Merge new facts into the existing "
            "summary, keep it concise (3-4 sentences), factual, no product advice."
        )},
        {"role": "user", "content": (
            f"Existing summary:\n{mem.summary}\n\n"
            f"New facts:\n- " + "\n- ".join(added) + "\n\n"
            "Return only the updated summary text."
        )},
    ]
    try:
        text = deps.llm.create(messages).content.strip()
        return text or mem.summary
    except LLMError:
        return mem.summary

"""Learning-library retrieval (EXECUTION.md §5).

A thin wrapper over the searchable learning library (Outcome 2). For now it
searches the seeded in-memory library; when ``RAG/`` is wired, swap the body to
call ``RAG`` (vector search) while keeping this tool signature.
"""
from __future__ import annotations

from typing import Any

from agent.deps import AgentDeps


def search(deps: AgentDeps, query: str, limit: int = 3) -> dict[str, Any]:
    if not query or not query.strip():
        return {"query": query, "results": []}
    hits = deps.store.search_library(query, limit=limit)
    return {
        "query": query,
        "results": [{"id": h["id"], "title": h["title"], "snippet": h["body"]} for h in hits],
    }

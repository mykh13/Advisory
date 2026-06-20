"""Document-writer service — generates artifact content with Gemini.

Reuses the agent's registry-backed ``LLM`` (Gemini via the custom OpenAI-compat
path). Optionally grounds the document in the seeded client memory so generated
docs reflect the longitudinal record. Compliance boundary carries over: the doc
frames areas to explore, never a product recommendation.
"""
from __future__ import annotations

import uuid

from pydantic import BaseModel

from agent.llm import DEFAULT_GEMINI_BASE_URL, LLM
from backend.app.config import Settings
from backend.app.schemas.documents import Artifact

_SYSTEM = (
    "You are a document writer for a licensed Malaysian financial advisor. "
    "Produce a clear, well-structured document in Markdown.\n"
    "COMPLIANCE: frame insights as 'areas to explore' with the licence each would "
    "require; never recommend a specific financial product. Factual, advisor-facing.\n"
    "Return strictly the JSON schema: a short descriptive title and the markdown body."
)


class _DocumentDraft(BaseModel):
    title: str
    markdown: str


def build_llm(settings: Settings) -> LLM:
    """Construct the Gemini-backed LLM from backend settings."""
    return LLM(
        provider="custom",
        model=settings.gemini_model,
        api_key=settings.gemini_api_key,
        base_url=DEFAULT_GEMINI_BASE_URL,
    )


def generate_document(
    settings: Settings,
    *,
    prompt: str,
    client_context: str = "",
    title_hint: str | None = None,
) -> Artifact:
    llm = build_llm(settings)
    user = prompt
    if client_context:
        user += f"\n\n[Client context — for grounding only]\n{client_context}"
    if title_hint:
        user += f"\n\n[Preferred title]: {title_hint}"

    draft = llm.complete_structured(
        [{"role": "system", "content": _SYSTEM}, {"role": "user", "content": user}],
        schema=_DocumentDraft,
        schema_name="DocumentDraft",
    )
    return Artifact(
        id=f"doc_{uuid.uuid4().hex[:12]}",
        title=draft.title or (title_hint or "Untitled document"),
        format="markdown",
        content=draft.markdown,
    )


def client_context(advisor_id: str, client_id: str) -> str:
    """Pull a compact client-memory snapshot from the agent seed store."""
    from agent.data.seed import get_store

    mem = get_store().get_client_memory(client_id)
    if mem is None:
        return ""
    parts = [f"Client: {mem.name}", f"Summary: {mem.summary}"]
    if mem.facts:
        parts.append("Known facts: " + "; ".join(mem.facts))
    if mem.promised_follow_ups:
        parts.append("Promised follow-ups: " + "; ".join(mem.promised_follow_ups))
    return "\n".join(parts)

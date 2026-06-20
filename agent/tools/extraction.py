"""Action + package-insight extraction (EXECUTION.md §5, §8).

Gemini structured output constrained to ``MeetingExtraction`` so the result maps
directly onto ``action_item`` / ``package_insight`` rows. Insight is framed as
*areas to explore* with the required licence — never a product recommendation.
Falls back to a lightweight heuristic when no model is available.
"""
from __future__ import annotations

from typing import Any

from agent.deps import AgentDeps
from agent.models.extraction import (
    ExtractedAction,
    ExtractedInsight,
    MeetingExtraction,
)

_SYSTEM = (
    "You extract structured intelligence from an advisor-client meeting transcript "
    "for a compliance-aware advisory platform.\n"
    "Return actions discussed (todos), package insights, and detected needs.\n"
    "RULES:\n"
    "- Insights are AREAS TO EXPLORE with a short rationale and the licence code "
    "they'd require — NEVER a product recommendation or product name.\n"
    "- detected_needs must be need codes (e.g. will_drafting, investment_unit_trust).\n"
    "- assignee_hint is 'advisor' or 'client'.\n"
    "- Output strictly matches the provided JSON schema."
)


def extract(deps: AgentDeps, text: str | None = None) -> dict[str, Any]:
    """Return a JSON-serializable ``MeetingExtraction``."""
    source = text or (deps.conversation.transcript() if deps.conversation else "")
    if not source.strip():
        return MeetingExtraction().model_dump()

    if deps.llm is not None:
        result = _extract_llm(deps, source)
        if result is not None:
            return result.model_dump()
    return _extract_heuristic(deps, source).model_dump()


def _extract_llm(deps: AgentDeps, text: str) -> MeetingExtraction | None:
    from agent.llm import LLMError

    messages = [
        {"role": "system", "content": _SYSTEM},
        {"role": "user", "content": f"Transcript:\n{text}"},
    ]
    try:
        return deps.llm.complete_structured(
            messages, schema=MeetingExtraction, schema_name="MeetingExtraction"
        )
    except LLMError:
        return None


def _extract_heuristic(deps: AgentDeps, text: str) -> MeetingExtraction:
    """Offline fallback: cue-based actions + need-derived insights."""
    from agent.tools.needs import detect

    needs = detect(deps, text).get("detected_needs", [])
    insights: list[ExtractedInsight] = []
    for code in needs:
        req = deps.store.need_requirement(code) or {}
        insights.append(
            ExtractedInsight(
                exploration_area=req.get("label", code),
                rationale=f"Mentioned in conversation; maps to need '{code}'.",
                required_licence_code=req.get("code") if req.get("kind") == "licence" else None,
            )
        )

    actions: list[ExtractedAction] = []
    low = text.lower()
    for cue, desc, who in (
        ("send", "Send the requested illustration/information to the client.", "advisor"),
        ("follow up", "Follow up with the client on the discussed item.", "advisor"),
        ("documents", "Collect required documents from the client.", "client"),
        ("call", "Schedule a follow-up call with the client.", "advisor"),
    ):
        if cue in low:
            actions.append(ExtractedAction(description=desc, assignee_hint=who))

    return MeetingExtraction(actions=actions, insights=insights, detected_needs=needs)

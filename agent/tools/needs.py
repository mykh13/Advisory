"""Client-need detection (EXECUTION.md §5).

Maps a conversation (or a free-text description) to need codes from the seeded
``NEED_REQUIREMENTS`` vocabulary. LLM-backed when a model is available, with a
deterministic keyword fallback so the demo works offline. Need codes feed the
deterministic routing tool — this is *detection*, never a routing decision.
"""
from __future__ import annotations

from typing import Any

from agent.deps import AgentDeps

# Keyword cues → need code (fallback path; also useful as steering for the LLM).
_NEED_CUES: dict[str, tuple[str, ...]] = {
    "will_drafting": ("will", "wasiat", "bequest", "inheritance document"),
    "trust_setup": ("trust", "trust deed", "trustee"),
    "estate_islamic_faraid": ("faraid", "islamic estate", "hibah", "shariah estate"),
    "tax_complex": ("tax", "lhdn", "tax planning", "corporate tax"),
    "investment_unit_trust": ("unit trust", "mutual fund", "asnb", "invest in funds"),
    "investment_linked_plan": ("investment-linked", "ilp", "investment linked"),
    "retirement_prs": ("prs", "private retirement", "retirement scheme"),
    "protection_life": ("life insurance", "life cover", "term life", "death benefit"),
    "protection_medical": ("medical card", "medical cover", "hospitalisation", "health insurance"),
    "protection_general": ("car insurance", "fire insurance", "general insurance", "motor"),
    "holistic_financial_plan": ("financial plan", "holistic", "comprehensive plan", "financial planning"),
}


def detect(deps: AgentDeps, text: str | None = None) -> dict[str, Any]:
    """Return ``{"detected_needs": [...]}`` for routing."""
    source = text or (deps.conversation.transcript() if deps.conversation else "")
    if not source.strip():
        return {"detected_needs": [], "note": "no conversation text provided"}

    needs = _detect_llm(deps, source) if deps.llm else None
    if needs is None:
        needs = _detect_keywords(source)
    # Keep only codes the requirement map knows about.
    known = set(deps.store.known_need_codes())
    needs = [n for n in dict.fromkeys(needs) if n in known]
    return {"detected_needs": needs}


def _detect_keywords(text: str) -> list[str]:
    low = text.lower()
    return [code for code, cues in _NEED_CUES.items() if any(cue in low for cue in cues)]


def _detect_llm(deps: AgentDeps, text: str) -> list[str] | None:
    from agent.llm import LLMError

    vocab = ", ".join(deps.store.known_need_codes())
    messages = [
        {"role": "system", "content": (
            "You detect client financial-advisory needs from a conversation. "
            "Return ONLY a JSON object {\"detected_needs\": [\"code\", ...]} using "
            f"codes strictly from this vocabulary: {vocab}. Use [] if none apply. "
            "Do not invent codes."
        )},
        {"role": "user", "content": text},
    ]
    try:
        result = deps.llm.create(messages)
        from agent.llm import _extract_json_object

        data = _extract_json_object(result.content) or {}
        needs = data.get("detected_needs")
        return [str(n) for n in needs] if isinstance(needs, list) else None
    except LLMError:
        return None

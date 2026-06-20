"""Morning-briefing assembly (Pillar 3, EXECUTION.md §5).

Aggregates the advisor's day from the store: due follow-ups, renewals, client
events, and outstanding promised actions. Mostly a presentation-layer roll-up of
data the system already holds; an optional LLM pass phrases the PA-style summary.
"""
from __future__ import annotations

from typing import Any

from agent.deps import AgentDeps

_ORDER = {"follow_up": 0, "cpd": 1, "renewal": 2, "event": 3}


def assemble(deps: AgentDeps, advisor_id: str | None = None) -> dict[str, Any]:
    """Return the structured briefing (+ optional narrative)."""
    aid = advisor_id or deps.advisor_id
    items = sorted(
        deps.store.briefing_for(aid),
        key=lambda it: (_ORDER.get(it.get("type", ""), 9), str(it.get("due") or "")),
    )
    advisor = deps.store.get_advisor(aid)
    briefing = {
        "advisor_id": aid,
        "advisor_name": advisor.name if advisor else aid,
        "item_count": len(items),
        "items": items,
        "narrative": _narrative(deps, advisor.name if advisor else aid, items),
    }
    return briefing


def _narrative(deps: AgentDeps, advisor_name: str, items: list[dict[str, Any]]) -> str:
    if not items:
        return f"Good morning {advisor_name}. Nothing pressing today."
    if deps.llm is None:
        lines = [f"Good morning {advisor_name}. Today you have {len(items)} item(s):"]
        for it in items:
            who = f" ({it['client']})" if it.get("client") else ""
            lines.append(f"- [{it.get('type')}]{who} {it.get('detail')} — due {it.get('due')}")
        return "\n".join(lines)

    from agent.llm import LLMError

    bullet = "\n".join(
        f"- {it.get('type')}: {it.get('detail')}"
        + (f" (client: {it['client']})" if it.get("client") else "")
        + f" [due {it.get('due')}]"
        for it in items
    )
    messages = [
        {"role": "system", "content": (
            "You are a personal assistant briefing a financial advisor for the day. "
            "Write a short, warm, prioritised briefing (4-6 lines). Advisor-facing only."
        )},
        {"role": "user", "content": f"Advisor: {advisor_name}\nItems:\n{bullet}"},
    ]
    try:
        return deps.llm.create(messages).content.strip()
    except LLMError:
        return f"Good morning {advisor_name}. You have {len(items)} item(s) today."

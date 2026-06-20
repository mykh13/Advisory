"""CPD-gated course suggestion (agents.md §5 Step 6, EXECUTION.md §5).

Deterministic over the seeded course catalogue and CPD records. If a need would
require a licence the advisor lacks, surface the course that unlocks it, with the
advisor's current CPD status. The parallel path to partner routing: the same
conversation that surfaces a partner can surface the advisor's growth path.
"""
from __future__ import annotations

from typing import Any

from agent.deps import AgentDeps


def suggest(deps: AgentDeps, need_code: str | None = None, licence_code: str | None = None) -> dict[str, Any]:
    """Suggest the course(s) that unlock a licence gap for the advisor."""
    store = deps.store
    target_licence = licence_code
    if target_licence is None and need_code is not None:
        req = store.need_requirement(need_code) or {}
        if req.get("kind") != "licence":
            return {
                "need_code": need_code,
                "gated": False,
                "note": "This need requires another profession, not a licence the advisor can earn.",
            }
        target_licence = req.get("code")

    if not target_licence:
        return {"gated": False, "note": "No licence gap specified."}

    held = store.advisor_licences(deps.advisor_id)
    if target_licence in held:
        return {
            "licence_code": target_licence,
            "gated": False,
            "note": f"Advisor already holds {target_licence}; no course needed.",
        }

    courses = store.courses_for_licence(target_licence)
    cpd = store.cpd_record(deps.advisor_id)
    return {
        "licence_code": target_licence,
        "need_code": need_code,
        "gated": True,
        "courses": [
            {
                "id": c.id,
                "title": c.title,
                "unlocks_licence": c.unlocks_licence,
                "cpd_points": c.cpd_points,
                "provider": c.provider,
            }
            for c in courses
        ],
        "cpd_status": cpd,
        "note": (
            f"To handle this yourself you'd need {target_licence}, which you don't "
            f"currently hold. {len(courses)} course(s) would unlock it."
        ),
    }

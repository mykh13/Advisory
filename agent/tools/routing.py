"""Partner-routing engine — THE MOAT (agents.md §5, EXECUTION.md §5).

Deterministic rules over seeded data. No model decides the partner; a model may
only phrase the rationale (and even that is built deterministically here so the
engine is correct and legible offline). The ReAct loop *calls* this tool; it
never computes the routing decision itself.

Pipeline per need:
  1. requirement(N)         — map need → licence/profession required to execute
  2. three-way routing      — SELF / INTERNAL / EXTERNAL
  3. compliance filter      — drop anyone lacking the capability (hard)
  4. three-factor ranking   — context fit, prior relationship, strength
  5. legible rationale      — "suggested because…" per candidate
"""
from __future__ import annotations

from datetime import date
from typing import Any

from agent.data.seed import CAPABILITY_LABELS, Partner, SeedStore
from agent.deps import AgentDeps
from agent.models.routing import Candidate, Requirement, RouteResult, RoutingClass

# Ranking weights (Step 3). Compliance is a hard pre-filter, not a weight.
_W_CONTEXT = 0.45      # specialty + segment + location fit
_W_RELATIONSHIP = 0.40  # prior collaboration (count + recency)
_W_STRENGTH = 0.15      # track record / outcomes


def route(deps: AgentDeps, need_code: str) -> dict[str, Any]:
    """Public tool entrypoint. Returns a JSON-serializable RouteResult."""
    store = deps.store
    requirement = _requirement(store, need_code)
    if requirement is None:
        return {
            "need_code": need_code,
            "error": "unknown_need",
            "known_needs": store.known_need_codes(),
        }

    advisor_licences = store.advisor_licences(deps.advisor_id)
    routing_class, can_self = _classify(requirement, advisor_licences)

    result = RouteResult(
        need_code=need_code,
        requirement=requirement,
        routing_class=routing_class,
        can_self_serve=can_self,
    )

    if routing_class is RoutingClass.self_serve:
        result.note = _self_serve_note(store, deps.advisor_id, requirement)
        return result.model_dump()

    kind = "internal" if routing_class is RoutingClass.internal else "external"
    candidates = store.candidate_partners(kind=kind, capability=requirement.code)  # compliance filter
    ranked = _rank(store, deps.advisor_id, requirement, candidates)
    result.candidates = ranked
    if not ranked:
        result.note = (
            f"No compliant {kind} partner holds {CAPABILITY_LABELS.get(requirement.code, requirement.code)} "
            "in the catalogue."
        )
    return result.model_dump()


# --------------------------------------------------------------------------- #
# Step 1 — requirement(N)
# --------------------------------------------------------------------------- #
def _requirement(store: SeedStore, need_code: str) -> Requirement | None:
    raw = store.need_requirement(need_code)
    if not raw:
        return None
    return Requirement(
        need_code=need_code,
        kind=raw["kind"],
        code=raw["code"],
        label=raw["label"],
        is_advisory=bool(raw["is_advisory"]),
    )


# --------------------------------------------------------------------------- #
# Step 2 — three-way routing
# --------------------------------------------------------------------------- #
def _classify(requirement: Requirement, advisor_licences: set[str]) -> tuple[RoutingClass, bool]:
    # A different profession entirely → always external.
    if requirement.kind == "profession":
        return RoutingClass.external, False
    # Advisory licence the advisor already holds → self-serve.
    if requirement.code in advisor_licences:
        return RoutingClass.self_serve, True
    # Advisory licence the advisor lacks → internal colleague.
    return RoutingClass.internal, False


# --------------------------------------------------------------------------- #
# Step 3 — filter (done by store.candidate_partners) + three-factor ranking
# --------------------------------------------------------------------------- #
def _rank(
    store: SeedStore,
    advisor_id: str,
    requirement: Requirement,
    candidates: list[Partner],
) -> list[Candidate]:
    advisor = store.get_advisor(advisor_id)
    advisor_location = advisor.location if advisor else ""

    scored: list[Candidate] = []
    for p in candidates:
        collab = store.collaboration_for(advisor_id, p.id)
        context_fit = _context_fit(requirement, p, advisor_location)
        relationship = _relationship_score(collab)
        score = (
            _W_CONTEXT * context_fit
            + _W_RELATIONSHIP * relationship
            + _W_STRENGTH * p.strength
        )
        scored.append(
            Candidate(
                partner_id=p.id,
                name=p.name,
                kind=p.kind,
                capability=requirement.code,
                specialty=p.specialty,
                location=p.location,
                prior_collaborations=int(collab.get("count") or 0),
                last_collaborated=collab.get("last"),
                score=round(score, 4),
                rationale=_rationale(requirement, p, collab),
            )
        )
    scored.sort(key=lambda c: c.score, reverse=True)
    return scored


def _context_fit(requirement: Requirement, partner: Partner, advisor_location: str) -> float:
    fit = 0.5
    label = CAPABILITY_LABELS.get(requirement.code, requirement.code).lower()
    specialty = partner.specialty.lower()
    # Specialty keyword overlap with the requirement label.
    if any(tok in specialty for tok in label.replace("(", " ").replace(")", " ").split() if len(tok) > 3):
        fit += 0.3
    # Same-location bonus (smoother in-person introductions).
    if advisor_location and partner.location == advisor_location:
        fit += 0.2
    return min(fit, 1.0)


def _relationship_score(collab: dict[str, Any]) -> float:
    count = int(collab.get("count") or 0)
    if count <= 0:
        return 0.0
    # Saturating on count, with a recency bonus for collaborations this year.
    base = min(count / 5.0, 0.8)
    last = collab.get("last")
    recency = 0.2 if (last and str(last) >= "2026-01-01") else 0.0
    return min(base + recency, 1.0)


# --------------------------------------------------------------------------- #
# Step 4 — legible rationale (deterministic; a model may re-phrase, not decide)
# --------------------------------------------------------------------------- #
def _rationale(requirement: Requirement, partner: Partner, collab: dict[str, Any]) -> str:
    cap = CAPABILITY_LABELS.get(requirement.code, requirement.code)
    parts = [f"Holds the {cap} required for {requirement.label}"]
    count = int(collab.get("count") or 0)
    if count:
        when = f", most recently {collab.get('last')}" if collab.get("last") else ""
        parts.append(f"has worked with you {count}×{when}")
    else:
        parts.append("no prior collaboration on record")
    if partner.specialty:
        parts.append(f"specialises in {partner.specialty}")
    return "Suggested because they " + "; ".join(parts) + "."


def _self_serve_note(store: SeedStore, advisor_id: str, requirement: Requirement) -> str:
    note = f"You can handle this yourself — you hold the {CAPABILITY_LABELS.get(requirement.code, requirement.code)}."
    cpd = store.cpd_record(advisor_id).get(requirement.code)
    if cpd and cpd.get("status") == "at_risk":
        note += (
            f" Note: your {requirement.code} CPD is at risk "
            f"({cpd.get('completed')}/{cpd.get('required')} hours)."
        )
    return note

"""Partner-routing contracts (agents.md §5, EXECUTION.md §5).

The routing decision is DETERMINISTIC rules over seeded data. A model may only
phrase the ``rationale`` string; it never decides the partner. These models carry
the visible reasoning that makes the moat legible.
"""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class RoutingClass(str, Enum):
    """The three-way routing outcome (agents.md §5, Step 2)."""

    self_serve = "self"        # advisor holds the licence; the need is in their profession
    internal = "internal"      # needs a different LICENCE (still advisory) -> colleague
    external = "external"      # needs a different PROFESSION (law/tax/trust/shariah)


class Requirement(BaseModel):
    """What executing a need actually requires."""

    need_code: str
    kind: str            # "licence" | "profession"
    code: str            # e.g. "FIMM", "ILP", "lawyer", "shariah"
    label: str
    is_advisory: bool    # advisory work (licence) vs another profession entirely


class Candidate(BaseModel):
    """A ranked partner suggestion with its visible reasoning."""

    partner_id: str
    name: str
    kind: str                       # "internal" | "external"
    capability: str                 # the licence/profession they hold for this need
    specialty: str = ""
    location: str = ""
    prior_collaborations: int = 0
    last_collaborated: str | None = None
    score: float = 0.0
    rationale: str = ""             # plain-language "suggested because…" (model may phrase)


class RouteResult(BaseModel):
    """The full, legible answer for one detected need."""

    need_code: str
    requirement: Requirement
    routing_class: RoutingClass
    can_self_serve: bool = False
    candidates: list[Candidate] = Field(default_factory=list)
    note: str = ""                  # e.g. self-serve message or CPD-lapsing flag

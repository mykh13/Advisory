"""Seeded in-memory store (the Postgres stand-in).

Realistic Malaysian financial-advisory data so the routing moat, CPD gating, and
briefing produce correct, legible output in a demo. Methods mirror the query
surface a future asyncpg layer will expose; tools never touch raw data directly.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


# --------------------------------------------------------------------------- #
# Need → requirement map (agents.md §5 Step 1). The single source of the moat:
# what licence or profession executing each need actually requires.
# kind="licence" + is_advisory=True  -> SELF or INTERNAL routing
# kind="profession"                  -> EXTERNAL routing
# --------------------------------------------------------------------------- #
NEED_REQUIREMENTS: dict[str, dict[str, Any]] = {
    "protection_life": {"kind": "licence", "code": "PCIL", "label": "Life insurance (PCIL)", "is_advisory": True},
    "protection_medical": {"kind": "licence", "code": "PCIL", "label": "Medical/health cover (PCIL)", "is_advisory": True},
    "protection_general": {"kind": "licence", "code": "PCEIA", "label": "General insurance (PCEIA)", "is_advisory": True},
    "investment_linked_plan": {"kind": "licence", "code": "ILP", "label": "Investment-linked plan (ILP module)", "is_advisory": True},
    "investment_unit_trust": {"kind": "licence", "code": "FIMM", "label": "Unit trusts (FIMM registration)", "is_advisory": True},
    "retirement_prs": {"kind": "licence", "code": "FIMM", "label": "Private Retirement Scheme (FIMM)", "is_advisory": True},
    "holistic_financial_plan": {"kind": "licence", "code": "RFP", "label": "Holistic financial planning (RFP/CFP)", "is_advisory": True},
    "will_drafting": {"kind": "profession", "code": "lawyer", "label": "Will / trust deed (lawyer or trust co.)", "is_advisory": False},
    "trust_setup": {"kind": "profession", "code": "trust", "label": "Trust establishment (licensed trust company)", "is_advisory": False},
    "estate_islamic_faraid": {"kind": "profession", "code": "shariah", "label": "Islamic estate distribution (Shariah specialist)", "is_advisory": False},
    "tax_complex": {"kind": "profession", "code": "tax_agent", "label": "Complex tax (accountant / tax agent)", "is_advisory": False},
}

# Human-readable labels for licences/professions used in rationale strings.
CAPABILITY_LABELS: dict[str, str] = {
    "PCEIA": "general insurance licence (PCEIA)",
    "PCIL": "life insurance licence (PCIL)",
    "ILP": "investment-linked plan module",
    "FIMM": "FIMM unit-trust registration",
    "RFP": "RFP/CFP professional designation",
    "lawyer": "legal practice (will & trust drafting)",
    "trust": "licensed trust company",
    "shariah": "Shariah estate (faraid) specialisation",
    "tax_agent": "licensed tax agent",
}


@dataclass
class Advisor:
    id: str
    name: str
    licences: set[str]
    segment: str = ""
    location: str = ""
    preferences: list[str] = field(default_factory=list)
    style_notes: str = ""


@dataclass
class Partner:
    id: str
    name: str
    kind: str                 # "internal" | "external"
    capabilities: set[str]    # licence codes (internal) or profession codes (external)
    specialty: str = ""
    location: str = ""
    strength: float = 0.6     # track-record / outcome score in [0,1]


@dataclass
class ClientMemory:
    client_id: str
    name: str
    summary: str = ""
    facts: list[str] = field(default_factory=list)
    promised_follow_ups: list[str] = field(default_factory=list)
    session_count: int = 0
    last_meeting: str | None = None


@dataclass
class Course:
    id: str
    title: str
    unlocks_licence: str
    cpd_points: int
    provider: str


class SeedStore:
    """A tiny in-memory database with the methods the tools need."""

    def __init__(self) -> None:
        self.advisors: dict[str, Advisor] = {}
        self.partners: dict[str, Partner] = {}
        self.collaboration: dict[tuple[str, str], dict[str, Any]] = {}
        self.client_memory: dict[str, ClientMemory] = {}
        self.courses: list[Course] = []
        self.cpd: dict[str, dict[str, dict[str, Any]]] = {}
        self.briefing_items: dict[str, list[dict[str, Any]]] = {}
        self.referrals: list[dict[str, Any]] = []
        self.library: list[dict[str, str]] = []
        self._seed()

    # ----------------------------- need map ----------------------------- #
    def need_requirement(self, need_code: str) -> dict[str, Any] | None:
        return NEED_REQUIREMENTS.get(need_code)

    def known_need_codes(self) -> list[str]:
        return sorted(NEED_REQUIREMENTS.keys())

    # ----------------------------- advisors ----------------------------- #
    def get_advisor(self, advisor_id: str) -> Advisor | None:
        return self.advisors.get(advisor_id)

    def advisor_licences(self, advisor_id: str) -> set[str]:
        adv = self.advisors.get(advisor_id)
        return set(adv.licences) if adv else set()

    # ----------------------------- partners ----------------------------- #
    def candidate_partners(self, *, kind: str, capability: str) -> list[Partner]:
        """Compliance filter (hard): only partners holding the capability."""
        return [
            p for p in self.partners.values()
            if p.kind == kind and capability in p.capabilities
        ]

    def collaboration_for(self, advisor_id: str, partner_id: str) -> dict[str, Any]:
        return self.collaboration.get((advisor_id, partner_id), {"count": 0, "last": None})

    # ----------------------------- memory ------------------------------- #
    def get_client_memory(self, client_id: str) -> ClientMemory | None:
        return self.client_memory.get(client_id)

    def save_client_memory(self, memory: ClientMemory) -> None:
        self.client_memory[memory.client_id] = memory

    # ----------------------------- learning ----------------------------- #
    def courses_for_licence(self, licence_code: str) -> list[Course]:
        return [c for c in self.courses if c.unlocks_licence == licence_code]

    def cpd_record(self, advisor_id: str) -> dict[str, dict[str, Any]]:
        return self.cpd.get(advisor_id, {})

    # ----------------------------- briefing ----------------------------- #
    def briefing_for(self, advisor_id: str) -> list[dict[str, Any]]:
        return self.briefing_items.get(advisor_id, [])

    # ----------------------------- referrals ---------------------------- #
    def log_referral(self, referral: dict[str, Any]) -> dict[str, Any]:
        record = {"id": f"ref_{len(self.referrals) + 1:03d}", **referral, "status": "logged"}
        self.referrals.append(record)
        return record

    # ----------------------------- library ------------------------------ #
    def search_library(self, query: str, *, limit: int = 3) -> list[dict[str, str]]:
        terms = [t for t in query.lower().split() if t]
        scored = []
        for doc in self.library:
            hay = (doc["title"] + " " + doc["body"]).lower()
            score = sum(hay.count(t) for t in terms)
            if score:
                scored.append((score, doc))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [doc for _, doc in scored[:limit]]

    # ------------------------------- seed ------------------------------- #
    def _seed(self) -> None:
        # Primary advisor: holds general + life, lacks ILP/FIMM/RFP.
        self.advisors["adv_001"] = Advisor(
            id="adv_001", name="Aisyah Rahman",
            licences={"PCEIA", "PCIL"}, segment="mass-affluent", location="Kuching",
            preferences=[
                "Prefer concise bullet summaries; lead with overdue follow-ups.",
                "Flag CPD gaps whenever suggesting a learning path.",
                "Use plain language — avoid jargon unless the advisor used it first.",
            ],
            style_notes="Concise, warm, compliance-first; plain Malay-English mix when helpful.",
        )
        self.advisors["adv_002"] = Advisor(
            id="adv_002", name="Daniel Wong",
            licences={"PCEIA", "PCIL", "FIMM", "ILP"}, segment="affluent", location="Kuala Lumpur",
            preferences=[
                "Default to holistic planning framing for affluent clients.",
                "Cross-sell unit-trust and ILP modules when needs are detected.",
            ],
            style_notes="Analytical and data-driven; prefers structured next steps.",
        )

        # Internal colleagues (advisory licences the primary advisor lacks).
        self.partners["par_int_01"] = Partner(
            id="par_int_01", name="Daniel Wong", kind="internal",
            capabilities={"FIMM", "ILP"}, specialty="unit trusts & ILP",
            location="Kuala Lumpur", strength=0.82,
        )
        self.partners["par_int_02"] = Partner(
            id="par_int_02", name="Priya Nair", kind="internal",
            capabilities={"FIMM"}, specialty="unit trusts & PRS",
            location="Kuching", strength=0.74,
        )
        self.partners["par_int_03"] = Partner(
            id="par_int_03", name="Hafiz Idris", kind="internal",
            capabilities={"RFP", "FIMM"}, specialty="holistic financial planning",
            location="Kuching", strength=0.88,
        )

        # External professionals (other professions entirely).
        self.partners["par_ext_01"] = Partner(
            id="par_ext_01", name="Lim & Co. (Estate Lawyers)", kind="external",
            capabilities={"lawyer", "trust"}, specialty="wills, trusts & estate",
            location="Kuching", strength=0.8,
        )
        self.partners["par_ext_02"] = Partner(
            id="par_ext_02", name="Ust. Zulkifli (Shariah Estate)", kind="external",
            capabilities={"shariah"}, specialty="faraid & Islamic estate",
            location="Kuching", strength=0.79,
        )
        self.partners["par_ext_03"] = Partner(
            id="par_ext_03", name="KCH Tax Advisory", kind="external",
            capabilities={"tax_agent"}, specialty="business & personal tax",
            location="Kuching", strength=0.7,
        )
        self.partners["par_ext_04"] = Partner(
            id="par_ext_04", name="Borneo Trust Bhd.", kind="external",
            capabilities={"trust", "lawyer"}, specialty="trust establishment",
            location="Kuala Lumpur", strength=0.72,
        )

        # Collaboration history for the primary advisor (prior-relationship factor).
        self.collaboration[("adv_001", "par_int_02")] = {"count": 4, "last": "2026-04-18"}
        self.collaboration[("adv_001", "par_ext_01")] = {"count": 2, "last": "2026-03-02"}
        self.collaboration[("adv_001", "par_int_01")] = {"count": 1, "last": "2025-11-10"}

        # Longitudinal client memory — seeded multi-session so the "third meeting"
        # beat is real (agents.md §2: memory is longitudinal).
        self.client_memory["cli_001"] = ClientMemory(
            client_id="cli_001", name="Mr Tan Wei Ming",
            summary=(
                "Married, two children. Runs a small F&B business. Holds basic life "
                "cover bought two meetings ago. Risk-aware, prefers conservative "
                "products."
            ),
            facts=[
                "Eldest child starting university in 2027 — flagged education planning.",
                "Opened a second F&B outlet in Q1 2026.",
                "Spouse is not currently covered.",
            ],
            promised_follow_ups=[
                "Send education-planning illustration (promised last meeting, not yet done).",
            ],
            session_count=2,
            last_meeting="2026-05-20",
        )

        # Courses that unlock the licences the primary advisor lacks.
        self.courses = [
            Course("crs_fimm", "FIMM Unit Trust Scheme (CUTS) Certification", "FIMM", 20, "FIMM"),
            Course("crs_ilp", "Investment-Linked Plan Module", "ILP", 15, "MII"),
            Course("crs_rfp", "Registered Financial Planner (RFP) Programme", "RFP", 40, "MFPC"),
        ]

        # CPD records (per licence) — drives the gated suggestion + lapse flags.
        self.cpd["adv_001"] = {
            "PCEIA": {"required": 20, "completed": 12, "status": "on_track"},
            "PCIL": {"required": 20, "completed": 8, "status": "at_risk"},
        }

        # Morning-briefing items (Pillar 3 aggregation).
        self.briefing_items["adv_001"] = [
            {"type": "follow_up", "client": "Mr Tan Wei Ming", "detail": "Education-planning illustration overdue", "due": "2026-06-19"},
            {"type": "renewal", "client": "Mr Tan Wei Ming", "detail": "Medical rider renewal", "due": "2026-07-01"},
            {"type": "event", "client": "Siti Aminah", "detail": "Birthday — courtesy check-in", "due": "2026-06-20"},
            {"type": "cpd", "client": None, "detail": "PCIL CPD at risk: 8/20 hours completed", "due": "2026-12-31"},
        ]

        # Tiny learning library (RAG stand-in until RAG/ is wired).
        self.library = [
            {"id": "lib_01", "title": "Education Planning Fundamentals",
             "body": "Structuring savings for tertiary education, takaful riders, PRS for long horizons."},
            {"id": "lib_02", "title": "Key-Man & Business Succession Cover",
             "body": "Protecting SME owners: key-man insurance, buy-sell agreements, business continuity."},
            {"id": "lib_03", "title": "FIMM Unit Trust Advisory Basics",
             "body": "Suitability, fund categories, fees and the FIMM registration requirement."},
        ]


_STORE: SeedStore | None = None


def get_store() -> SeedStore:
    """Process-wide singleton seed store."""
    global _STORE
    if _STORE is None:
        _STORE = SeedStore()
    return _STORE

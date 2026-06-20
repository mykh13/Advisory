"""Structured-extraction contract (EXECUTION.md §8).

Gemini structured output is constrained to this shape so it maps directly onto
``action_item`` / ``package_insight`` rows. Insight is framed as *areas to
explore* with the licence each would require — never a product recommendation
(agents.md: "the AI prompts, the licensed human decides").
"""
from __future__ import annotations

from pydantic import BaseModel, Field


class ExtractedAction(BaseModel):
    description: str
    suggested_due_date: str | None = None  # ISO date or natural ("next week")
    assignee_hint: str | None = None       # "advisor" | "client"


class ExtractedInsight(BaseModel):
    exploration_area: str
    rationale: str
    required_licence_code: str | None = None  # mapped licence, NOT a product name


class MeetingExtraction(BaseModel):
    actions: list[ExtractedAction] = Field(default_factory=list)
    insights: list[ExtractedInsight] = Field(default_factory=list)
    detected_needs: list[str] = Field(default_factory=list)  # need codes for routing

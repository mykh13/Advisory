"""Agent-internal Pydantic models.

The normalised ``Conversation`` contract lives here for now; per EXECUTION.md §4
it will move to ``backend/app/schemas`` once the backend exists, and both ``asr``
and ``agent`` will import it from there. Keeping it here keeps the agent runnable
standalone today.
"""

from agent.models.conversation import (
    Conversation,
    ConversationTurn,
    Speaker,
    SourceType,
)
from agent.models.extraction import (
    ExtractedAction,
    ExtractedInsight,
    MeetingExtraction,
)
from agent.models.routing import (
    Candidate,
    Requirement,
    RouteResult,
    RoutingClass,
)

__all__ = [
    "Conversation",
    "ConversationTurn",
    "Speaker",
    "SourceType",
    "ExtractedAction",
    "ExtractedInsight",
    "MeetingExtraction",
    "Candidate",
    "Requirement",
    "RouteResult",
    "RoutingClass",
]

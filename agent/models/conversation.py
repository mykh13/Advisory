"""The normalised Conversation contract (EXECUTION.md §4).

Every capture path (live recording, text upload, chatbot export) resolves to this
one shape, and the agent only ever consumes this shape. This is the single
convergence point that makes the platform source-agnostic.

NOTE: this is the canonical definition for now. When ``backend/app/schemas`` is
built it should host this contract and ``asr``/``agent`` import it from there.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class SourceType(str, Enum):
    recording = "recording"
    text = "text"
    chatbot = "chatbot"


class Speaker(str, Enum):
    advisor = "advisor"
    client = "client"


class ConversationTurn(BaseModel):
    speaker: Speaker
    content: str
    ts: float = 0.0  # seconds offset from session start


class Conversation(BaseModel):
    client_id: str
    advisor_id: str
    source_type: SourceType
    occurred_at: datetime = Field(default_factory=datetime.utcnow)
    turns: list[ConversationTurn] = Field(default_factory=list)

    def transcript(self) -> str:
        """Render turns as a readable transcript for prompting / extraction."""
        return "\n".join(f"{t.speaker.value.title()}: {t.content}" for t in self.turns)

    @classmethod
    def from_text(
        cls,
        text: str,
        *,
        client_id: str,
        advisor_id: str,
        source_type: SourceType = SourceType.text,
    ) -> "Conversation":
        """Parse a pasted transcript into turns.

        Accepts ``Advisor:`` / ``Client:`` prefixed lines; unlabelled lines are
        attached to the previous speaker (or default to the client).
        """
        turns: list[ConversationTurn] = []
        ts = 0.0
        for raw in text.splitlines():
            line = raw.strip()
            if not line:
                continue
            speaker = Speaker.client
            content = line
            lowered = line.lower()
            if lowered.startswith("advisor:") or lowered.startswith("agent:"):
                speaker, content = Speaker.advisor, line.split(":", 1)[1].strip()
            elif lowered.startswith("client:") or lowered.startswith("customer:"):
                speaker, content = Speaker.client, line.split(":", 1)[1].strip()
            elif turns:
                # continuation of the previous turn
                turns[-1].content += " " + content
                continue
            turns.append(ConversationTurn(speaker=speaker, content=content, ts=ts))
            ts += 1.0
        return cls(
            client_id=client_id,
            advisor_id=advisor_id,
            source_type=source_type,
            turns=turns,
        )

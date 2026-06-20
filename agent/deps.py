"""Shared dependency bundle handed to every tool.

The ReAct loop builds one ``AgentDeps`` and threads it through tool execution.
Tools read/write via ``store`` and may call ``llm`` for extraction/summarisation
— but the routing decision never depends on ``llm`` (see tools/routing.py).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:  # avoid import cycles / heavy imports at module load
    from agent.data.seed import SeedStore
    from agent.llm import LLM
    from agent.models.conversation import Conversation


@dataclass
class AgentDeps:
    store: "SeedStore"
    llm: Optional["LLM"] = None
    advisor_id: str = "adv_001"
    client_id: str = "cli_001"
    conversation: Optional["Conversation"] = None
    session_id: str | None = None

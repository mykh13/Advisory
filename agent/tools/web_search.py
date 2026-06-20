"""web_search tool — OpenClaw OSS provider stack."""
from __future__ import annotations

from typing import Any

from agent.deps import AgentDeps
from agent.tools.web.config import load_web_tools_config
from agent.tools.web.providers.runtime import run_web_search


def search(deps: AgentDeps, query: str, count: int | None = None) -> dict[str, Any]:
    _ = deps
    return run_web_search(query, limit=count, config=load_web_tools_config())

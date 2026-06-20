"""Web search provider plugins."""

from agent.tools.web.providers.duckduckgo import DuckDuckGoProvider
from agent.tools.web.providers.runtime import list_providers, resolve_candidates, run_web_search
from agent.tools.web.providers.searxng import SearXNGProvider

__all__ = [
    "DuckDuckGoProvider",
    "SearXNGProvider",
    "list_providers",
    "resolve_candidates",
    "run_web_search",
]

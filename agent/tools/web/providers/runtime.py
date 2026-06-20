"""Provider registry and auto-fallback (OpenClaw web-search/runtime parity)."""
from __future__ import annotations

from typing import Any

from agent.tools.web.cache import TtlCache
from agent.tools.web.config import WebToolsConfig, load_web_tools_config
from agent.tools.web.providers.base import WebSearchProvider
from agent.tools.web.providers.duckduckgo import DuckDuckGoProvider
from agent.tools.web.providers.searxng import SearXNGProvider

_PROVIDERS: list[WebSearchProvider] = [SearXNGProvider(), DuckDuckGoProvider()]
_SEARCH_CACHE = TtlCache()
_AUTO_ORDER = ["searxng", "duckduckgo"]


def list_providers() -> list[WebSearchProvider]:
    return list(_PROVIDERS)


def resolve_candidates(config: WebToolsConfig) -> list[WebSearchProvider]:
    available = [p for p in _PROVIDERS if p.is_available(config)]
    if not available:
        return []

    provider_id = (config.search_provider or "auto").lower()
    if provider_id != "auto":
        chosen = next((p for p in available if p.name == provider_id), None)
        return [chosen] if chosen else []

    ordered: list[WebSearchProvider] = []
    for name in _AUTO_ORDER:
        match = next((p for p in available if p.name == name), None)
        if match:
            ordered.append(match)
    for provider in available:
        if provider not in ordered:
            ordered.append(provider)
    return ordered


def run_web_search(query: str, *, limit: int | None = None, config: WebToolsConfig | None = None) -> dict[str, Any]:
    cfg = config or load_web_tools_config()
    if not cfg.search_enabled:
        return {"success": False, "error": "web_search is disabled"}

    clean_query = (query or "").strip()
    if not clean_query:
        return {"success": False, "error": "query is required"}

    result_limit = limit if limit is not None else cfg.search_max_results
    result_limit = max(1, min(int(result_limit), 10))
    candidates = resolve_candidates(cfg)
    if not candidates:
        return {
            "success": False,
            "error": "No web search provider is configured. Set SEARXNG_BASE_URL or WEB_SEARCH_PROVIDER=duckduckgo.",
        }

    cache_key = _SEARCH_CACHE.make_key(
        {
            "provider": cfg.search_provider,
            "query": clean_query,
            "limit": result_limit,
            "searxng": cfg.searxng_base_url,
        }
    )
    ttl_seconds = cfg.search_cache_ttl_minutes * 60
    cached = _SEARCH_CACHE.get(cache_key)
    if cached is not None:
        return {**cached, "cached": True}

    explicit = cfg.search_provider != "auto"
    last_error: dict[str, Any] | None = None
    for provider in candidates:
        result = provider.search(clean_query, limit=result_limit, config=cfg)
        if result.get("success"):
            _SEARCH_CACHE.set(cache_key, result, ttl_seconds)
            return result
        last_error = result
        if explicit:
            break

    return last_error or {"success": False, "error": "web_search failed"}

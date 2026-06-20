"""Environment-driven configuration for web search, fetch, and browser tools."""
from __future__ import annotations

import os
from dataclasses import dataclass


def _env(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()


def _env_bool(name: str, default: bool = False) -> bool:
    raw = _env(name)
    if not raw:
        return default
    return raw.lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = _env(name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class WebToolsConfig:
    search_enabled: bool = True
    search_provider: str = "auto"
    search_max_results: int = 5
    search_timeout_seconds: int = 20
    search_cache_ttl_minutes: int = 15
    searxng_base_url: str = ""
    ddg_region: str = ""
    ddg_safe_search: str = "moderate"
    fetch_enabled: bool = True
    fetch_max_chars: int = 20_000
    fetch_max_bytes: int = 750_000
    fetch_timeout_seconds: int = 30
    fetch_max_redirects: int = 3
    fetch_readability: bool = True
    fetch_cache_ttl_minutes: int = 15
    allow_private_urls: bool = False
    browser_enabled: bool = True
    browser_headless: bool = True
    browser_timeout_seconds: int = 30
    fetch_browser_fallback: bool = True
    fetch_min_content_chars: int = 200
    fetch_js_shell_detect: bool = True
    browser_wait_until: str = "networkidle"
    browser_block_media: bool = True
    browser_post_wait_ms: int = 1500


def load_web_tools_config() -> WebToolsConfig:
    browser_enabled = _env_bool("WEB_BROWSER_ENABLED", True)
    wait_until = _env("WEB_BROWSER_WAIT_UNTIL", "networkidle").lower() or "networkidle"
    if wait_until not in {"networkidle", "domcontentloaded", "load", "commit"}:
        wait_until = "networkidle"
    return WebToolsConfig(
        search_enabled=_env_bool("WEB_SEARCH_ENABLED", True),
        search_provider=_env("WEB_SEARCH_PROVIDER", "auto").lower() or "auto",
        search_max_results=max(1, min(_env_int("WEB_SEARCH_MAX_RESULTS", 5), 10)),
        search_timeout_seconds=max(5, _env_int("WEB_SEARCH_TIMEOUT_SECONDS", 20)),
        search_cache_ttl_minutes=max(0, _env_int("WEB_SEARCH_CACHE_TTL_MINUTES", 15)),
        searxng_base_url=_env("SEARXNG_BASE_URL") or _env("SEARXNG_URL"),
        ddg_region=_env("DDG_REGION"),
        ddg_safe_search=_env("DDG_SAFE_SEARCH", "moderate") or "moderate",
        fetch_enabled=_env_bool("WEB_FETCH_ENABLED", True),
        fetch_max_chars=max(1000, _env_int("WEB_FETCH_MAX_CHARS", 20_000)),
        fetch_max_bytes=max(32_000, _env_int("WEB_FETCH_MAX_BYTES", 750_000)),
        fetch_timeout_seconds=max(5, _env_int("WEB_FETCH_TIMEOUT_SECONDS", 30)),
        fetch_max_redirects=max(0, min(_env_int("WEB_FETCH_MAX_REDIRECTS", 3), 10)),
        fetch_readability=_env_bool("WEB_FETCH_READABILITY", True),
        fetch_cache_ttl_minutes=max(0, _env_int("WEB_FETCH_CACHE_TTL_MINUTES", 15)),
        allow_private_urls=_env_bool("WEB_ALLOW_PRIVATE_URLS", False),
        browser_enabled=browser_enabled,
        browser_headless=_env_bool("WEB_BROWSER_HEADLESS", True),
        browser_timeout_seconds=max(5, _env_int("WEB_BROWSER_TIMEOUT_SECONDS", 30)),
        fetch_browser_fallback=_env_bool("WEB_FETCH_BROWSER_FALLBACK", browser_enabled),
        fetch_min_content_chars=max(0, _env_int("WEB_FETCH_MIN_CONTENT_CHARS", 200)),
        fetch_js_shell_detect=_env_bool("WEB_FETCH_JS_SHELL_DETECT", True),
        browser_wait_until=wait_until,
        browser_block_media=_env_bool("WEB_BROWSER_BLOCK_MEDIA", True),
        browser_post_wait_ms=max(0, _env_int("WEB_BROWSER_POST_WAIT_MS", 1500)),
    )

"""Provider profile registry for live / ASR models."""

from __future__ import annotations

import logging
import threading
from urllib.parse import quote, urlencode

from asr.model_registry.types import LiveProviderProfile

logger = logging.getLogger(__name__)

_REGISTRY: dict[str, LiveProviderProfile] = {}
_ALIASES: dict[str, str] = {}
_lock = threading.Lock()
_discovered = False


def register_provider(profile: LiveProviderProfile) -> None:
    """Register a live provider profile by canonical name and aliases."""
    if not isinstance(profile, LiveProviderProfile):
        raise TypeError(
            f"register_provider() expects a LiveProviderProfile instance, "
            f"got {type(profile).__name__}"
        )
    if not profile.name.strip():
        raise ValueError("LiveProviderProfile.name must be non-empty")

    with _lock:
        _REGISTRY[profile.name] = profile
        for alias in profile.aliases:
            _ALIASES[alias] = profile.name


def get_provider_profile(name: str) -> LiveProviderProfile | None:
    """Look up a provider profile by canonical name or alias."""
    if not _discovered:
        _discover_builtin_providers()
    canonical = _ALIASES.get(name, name)
    return _REGISTRY.get(canonical)


def list_providers() -> list[LiveProviderProfile]:
    """Return all registered live provider profiles."""
    if not _discovered:
        _discover_builtin_providers()
    with _lock:
        seen: set[int] = set()
        result: list[LiveProviderProfile] = []
        for profile in _REGISTRY.values():
            pid = id(profile)
            if pid not in seen:
                seen.add(pid)
                result.append(profile)
    return sorted(result, key=lambda p: p.name)


def build_ws_url(
    profile: LiveProviderProfile,
    *,
    api_key: str,
    model: str | None = None,
    url_style: str = "service",
    base_ws_url: str | None = None,
) -> str:
    """Build a provider WebSocket URL with auth query params."""
    base = (base_ws_url or profile.base_ws_url).rstrip("/")

    if url_style == "model" and model:
        model_id = model.removeprefix("models/")
        base = (
            "wss://generativelanguage.googleapis.com/v1beta/models/"
            f"{quote(model_id, safe='')}:BidiGenerateContent"
        )
        params = urlencode({"key": api_key, "alt": "ws"})
        return f"{base}?{params}"

    if profile.auth_type == "api_key_query" and api_key:
        separator = "&" if "?" in base else "?"
        return f"{base}{separator}{urlencode({'key': api_key})}"

    return base


def _discover_builtin_providers() -> None:
    """Import built-in provider modules so they self-register."""
    global _discovered
    if _discovered:
        return
    _discovered = True

    try:
        __import__("asr.model_registry.providers.gemini")
    except ImportError as exc:
        logger.warning("Failed to import gemini live provider: %s", exc)

    try:
        __import__("asr.model_registry.providers.google_cloud_stt")
    except ImportError as exc:
        logger.warning("Failed to import google_cloud_stt provider: %s", exc)


def _reset_for_tests() -> None:
    """Clear the registry. Test-only."""
    global _discovered
    with _lock:
        _REGISTRY.clear()
        _ALIASES.clear()
    _discovered = False

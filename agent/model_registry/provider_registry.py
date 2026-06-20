"""Provider profile registry with alias resolution."""

from __future__ import annotations

import logging
import threading

from agent.model_registry.types import ProviderProfile

logger = logging.getLogger(__name__)

_REGISTRY: dict[str, ProviderProfile] = {}
_ALIASES: dict[str, str] = {}
_lock = threading.Lock()
_discovered = False


def register_provider(profile: ProviderProfile) -> None:
    """Register a provider profile by canonical name and aliases."""
    if not isinstance(profile, ProviderProfile):
        raise TypeError(
            f"register_provider() expects a ProviderProfile instance, "
            f"got {type(profile).__name__}"
        )
    if not profile.name.strip():
        raise ValueError("ProviderProfile.name must be non-empty")

    with _lock:
        _REGISTRY[profile.name] = profile
        for alias in profile.aliases:
            _ALIASES[alias] = profile.name


def get_provider_profile(name: str) -> ProviderProfile | None:
    """Look up a provider profile by canonical name or alias."""
    if not _discovered:
        _discover_builtin_providers()
    canonical = _ALIASES.get(name, name)
    return _REGISTRY.get(canonical)


def list_providers() -> list[ProviderProfile]:
    """Return all registered provider profiles."""
    if not _discovered:
        _discover_builtin_providers()
    with _lock:
        seen: set[int] = set()
        result: list[ProviderProfile] = []
        for profile in _REGISTRY.values():
            pid = id(profile)
            if pid not in seen:
                seen.add(pid)
                result.append(profile)
    return sorted(result, key=lambda p: p.name)


def _discover_builtin_providers() -> None:
    """Import built-in provider modules so they self-register."""
    global _discovered
    if _discovered:
        return
    _discovered = True

    for module_name in ("anthropic", "openai", "deepseek", "custom"):
        try:
            __import__(f"agent.model_registry.providers.{module_name}")
        except ImportError as exc:
            logger.warning("Failed to import provider %s: %s", module_name, exc)


def _reset_for_tests() -> None:
    """Clear the registry. Test-only."""
    global _discovered
    with _lock:
        _REGISTRY.clear()
        _ALIASES.clear()
    _discovered = False

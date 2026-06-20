"""Runtime provider resolution — credentials, api_mode, base_url."""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlparse

from agent.model_registry.auth_registry import AUTH_REGISTRY, AuthError, resolve_provider
from agent.model_registry.provider_registry import get_provider_profile
from agent.model_registry.types import RuntimeConfig


def _getenv(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _has_usable_secret(value: str | None) -> bool:
    if not value or not isinstance(value, str):
        return False
    cleaned = value.strip()
    if len(cleaned) < 4:
        return False
    return cleaned.lower() not in {"changeme", "placeholder", "your_api_key"}


def _detect_api_mode_for_url(base_url: str) -> str | None:
    """Auto-detect api_mode from base URL shape."""
    normalized = (base_url or "").strip().lower().rstrip("/")
    hostname = urlparse(normalized).hostname or ""
    path = urlparse(normalized).path.rstrip("/")

    if hostname == "api.openai.com":
        return "codex_responses"
    if path.endswith("/anthropic") or path.endswith("/anthropic/v1"):
        return "anthropic_messages"
    return None


def _resolve_api_key(provider_id: str) -> tuple[str, str]:
    config = AUTH_REGISTRY.get(provider_id)
    if config is None:
        return "", ""

    for env_var in config.api_key_env_vars:
        value = _getenv(env_var)
        if _has_usable_secret(value):
            return value, env_var.lower()

    return "", ""


def _resolve_base_url(
    provider_id: str,
    *,
    explicit_base_url: str | None = None,
    model_cfg: dict[str, Any] | None = None,
) -> str:
    if explicit_base_url:
        return explicit_base_url.rstrip("/")

    model_cfg = model_cfg or {}
    cfg_base_url = str(model_cfg.get("base_url") or "").strip()
    if cfg_base_url:
        return cfg_base_url.rstrip("/")

    config = AUTH_REGISTRY.get(provider_id)
    if config is None:
        return ""

    if config.base_url_env_var:
        env_base = _getenv(config.base_url_env_var)
        if env_base:
            return env_base.rstrip("/")

    return config.inference_base_url.rstrip("/")


def _resolve_api_mode(
    provider_id: str,
    *,
    base_url: str,
    model_cfg: dict[str, Any] | None = None,
    target_model: str | None = None,
) -> str:
    model_cfg = model_cfg or {}

    profile = get_provider_profile(provider_id)
    if profile and profile.api_mode:
        default_mode = profile.api_mode
    else:
        default_mode = "chat_completions"

    cfg_mode = str(model_cfg.get("api_mode") or "").strip()
    if cfg_mode:
        return cfg_mode

    detected = _detect_api_mode_for_url(base_url)
    if detected:
        return detected

    _ = target_model  # reserved for per-model routing in future
    return default_mode


def resolve_runtime_provider(
    *,
    requested: str | None = None,
    explicit_api_key: str | None = None,
    explicit_base_url: str | None = None,
    target_model: str | None = None,
    model_cfg: dict[str, Any] | None = None,
) -> RuntimeConfig:
    """Resolve runtime provider credentials for agent execution."""
    requested_provider = normalize_requested(requested)
    provider_id = resolve_provider(
        requested_provider,
        explicit_api_key=explicit_api_key,
        explicit_base_url=explicit_base_url,
    )

    if explicit_api_key:
        base_url = _resolve_base_url(
            provider_id,
            explicit_base_url=explicit_base_url,
            model_cfg=model_cfg,
        )
        api_mode = _resolve_api_mode(
            provider_id,
            base_url=base_url,
            model_cfg=model_cfg,
            target_model=target_model,
        )
        return RuntimeConfig(
            provider=provider_id,
            api_mode=api_mode,
            base_url=base_url,
            api_key=explicit_api_key.strip(),
            source="explicit",
            requested_provider=requested_provider,
            model=target_model or "",
        )

    if provider_id == "custom":
        base_url = _resolve_base_url(
            provider_id,
            explicit_base_url=explicit_base_url,
            model_cfg=model_cfg,
        )
        if not base_url:
            raise AuthError(
                "Custom provider requires model.base_url or explicit_base_url",
                code="missing_base_url",
            )
        api_mode = _resolve_api_mode(
            provider_id,
            base_url=base_url,
            model_cfg=model_cfg,
            target_model=target_model,
        )
        return RuntimeConfig(
            provider="custom",
            api_mode=api_mode,
            base_url=base_url,
            api_key=_getenv("OPENAI_API_KEY") or "ollama",
            source="custom-endpoint",
            requested_provider=requested_provider,
            model=target_model or "",
        )

    api_key, source = _resolve_api_key(provider_id)
    if not api_key and provider_id != "custom":
        raise AuthError(
            f"No credentials found for provider '{provider_id}'",
            code="missing_credentials",
        )

    base_url = _resolve_base_url(
        provider_id,
        explicit_base_url=explicit_base_url,
        model_cfg=model_cfg,
    )
    api_mode = _resolve_api_mode(
        provider_id,
        base_url=base_url,
        model_cfg=model_cfg,
        target_model=target_model,
    )

    return RuntimeConfig(
        provider=provider_id,
        api_mode=api_mode,
        base_url=base_url,
        api_key=api_key,
        source=source,
        requested_provider=requested_provider,
        model=target_model or "",
    )


def normalize_requested(requested: str | None) -> str:
    return (requested or "auto").strip().lower()

"""Authentication provider registry and name resolution."""

from __future__ import annotations

import os
from typing import Optional

from agent.model_registry.types import AuthProviderConfig

AUTH_REGISTRY: dict[str, AuthProviderConfig] = {
    "anthropic": AuthProviderConfig(
        id="anthropic",
        name="Anthropic",
        auth_type="api_key",
        inference_base_url="https://api.anthropic.com",
        api_key_env_vars=("ANTHROPIC_API_KEY", "ANTHROPIC_TOKEN"),
    ),
    "openai": AuthProviderConfig(
        id="openai",
        name="OpenAI",
        auth_type="api_key",
        inference_base_url="https://api.openai.com/v1",
        api_key_env_vars=("OPENAI_API_KEY",),
        base_url_env_var="OPENAI_BASE_URL",
    ),
    "openrouter": AuthProviderConfig(
        id="openrouter",
        name="OpenRouter",
        auth_type="api_key",
        inference_base_url="https://openrouter.ai/api/v1",
        api_key_env_vars=("OPENROUTER_API_KEY",),
        base_url_env_var="OPENROUTER_BASE_URL",
    ),
    "deepseek": AuthProviderConfig(
        id="deepseek",
        name="DeepSeek",
        auth_type="api_key",
        inference_base_url="https://api.deepseek.com/v1",
        api_key_env_vars=("DEEPSEEK_API_KEY",),
    ),
    "custom": AuthProviderConfig(
        id="custom",
        name="Custom / Local",
        auth_type="api_key",
        inference_base_url="",
        api_key_env_vars=(),
    ),
}

_PROVIDER_ALIASES: dict[str, str] = {
    "claude": "anthropic",
    "claude-code": "anthropic",
    "gpt": "openai",
    "ollama": "custom",
    "local": "custom",
    "vllm": "custom",
    "llamacpp": "custom",
}


class AuthError(Exception):
    """Raised when provider resolution or credential lookup fails."""

    def __init__(self, message: str, *, code: str = "auth_error") -> None:
        super().__init__(message)
        self.code = code


def normalize_provider_name(name: str | None) -> str:
    """Normalize a provider name, resolving aliases."""
    normalized = (name or "auto").strip().lower()
    return _PROVIDER_ALIASES.get(normalized, normalized)


def _has_usable_secret(value: str | None) -> bool:
    if not value or not isinstance(value, str):
        return False
    cleaned = value.strip()
    if len(cleaned) < 4:
        return False
    return cleaned.lower() not in {"changeme", "placeholder", "your_api_key"}


def _resolve_api_key(provider_id: str) -> tuple[str, str]:
    """Return (api_key, source) for an API-key provider."""
    config = AUTH_REGISTRY.get(provider_id)
    if config is None:
        return "", ""

    for env_var in config.api_key_env_vars:
        value = os.getenv(env_var, "").strip()
        if _has_usable_secret(value):
            return value, env_var.lower()

    return "", ""


def resolve_provider(
    requested: str | None = None,
    *,
    explicit_api_key: str | None = None,
    explicit_base_url: str | None = None,
) -> str:
    """Determine which inference provider to use."""
    normalized = normalize_provider_name(requested)

    if normalized == "openrouter":
        return "openrouter"
    if normalized == "custom":
        return "custom"
    if normalized in AUTH_REGISTRY:
        return normalized
    if normalized != "auto":
        raise AuthError(f"Unknown provider '{normalized}'", code="invalid_provider")

    if explicit_api_key or explicit_base_url:
        return "openrouter"

    for provider_id in ("anthropic", "openai", "deepseek", "openrouter"):
        api_key, _ = _resolve_api_key(provider_id)
        if api_key:
            return provider_id

    return "openrouter"

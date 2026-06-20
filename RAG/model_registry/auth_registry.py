"""Authentication provider registry for embedding providers."""

from __future__ import annotations

import os
from typing import Optional

from RAG.model_registry.types import AuthProviderConfig

AUTH_REGISTRY: dict[str, AuthProviderConfig] = {
    "gemini": AuthProviderConfig(
        id="gemini",
        name="Google Gemini Embeddings",
        auth_type="api_key_query",
        api_key_env_vars=("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        base_url_env_var="GEMINI_EMBEDDING_BASE_URL",
        default_base_url="https://generativelanguage.googleapis.com/v1beta",
    ),
}

_PROVIDER_ALIASES: dict[str, str] = {
    "google": "gemini",
    "google-ai": "gemini",
    "gemini-embeddings": "gemini",
    "embeddings": "gemini",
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


def resolve_embedding_provider(
    requested: str | None = None,
    *,
    explicit_api_key: str | None = None,
) -> str:
    """Determine which embedding provider to use."""
    normalized = normalize_provider_name(requested)

    if normalized == "auto":
        if explicit_api_key:
            return "gemini"
        api_key, _ = _resolve_api_key("gemini")
        if api_key:
            return "gemini"
        raise AuthError(
            "No Gemini embedding credentials found. Set GEMINI_API_KEY or GOOGLE_API_KEY.",
            code="missing_credentials",
        )

    if normalized in AUTH_REGISTRY:
        return normalized

    raise AuthError(f"Unknown embedding provider '{normalized}'", code="invalid_provider")

"""Authentication provider registry for live / ASR providers."""

from __future__ import annotations

import json
import os
from typing import Optional

from asr.model_registry.types import AuthProviderConfig

AUTH_REGISTRY: dict[str, AuthProviderConfig] = {
    "gemini": AuthProviderConfig(
        id="gemini",
        name="Google Gemini Live",
        auth_type="api_key_query",
        api_key_env_vars=("GEMINI_API_KEY", "GOOGLE_API_KEY"),
        ws_url_env_var="GEMINI_LIVE_WS_URL",
        default_ws_url=(
            "wss://generativelanguage.googleapis.com/ws/"
            "google.ai.generativelanguage.v1beta.GenerativeService."
            "BidiGenerateContent"
        ),
    ),
    "google_cloud_stt": AuthProviderConfig(
        id="google_cloud_stt",
        name="Google Cloud Speech-to-Text",
        auth_type="application_default_credentials",
        api_key_env_vars=(),
        ws_url_env_var="GCP_STT_API_ENDPOINT",
        default_ws_url="",
    ),
}

_PROVIDER_ALIASES: dict[str, str] = {
    "google": "gemini",
    "google-ai": "gemini",
    "gemini-live": "gemini",
    "live": "gemini",
    "gemini_live": "gemini",
    "gcp_stt": "google_cloud_stt",
    "google-stt": "google_cloud_stt",
    "cloud-stt": "google_cloud_stt",
    "speech-to-text": "google_cloud_stt",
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


def resolve_live_provider(
    requested: str | None = None,
    *,
    explicit_api_key: str | None = None,
) -> str:
    """Determine which live provider to use."""
    normalized = normalize_provider_name(requested)

    if normalized in {"google_cloud_stt", "gcp_stt"}:
        raise AuthError(
            "Provider 'google_cloud_stt' uses Cloud Speech-to-Text, not Gemini Live. "
            "Use resolve_stt_provider() or set ASR_PROVIDER=gcp_stt.",
            code="invalid_provider",
        )

    if normalized == "auto":
        if explicit_api_key:
            return "gemini"
        api_key, _ = _resolve_api_key("gemini")
        if api_key:
            return "gemini"
        raise AuthError(
            "No Gemini Live credentials found. Set GEMINI_API_KEY or GOOGLE_API_KEY.",
            code="missing_credentials",
        )

    if normalized in AUTH_REGISTRY:
        return normalized

    raise AuthError(f"Unknown live provider '{normalized}'", code="invalid_provider")


def _resolve_project_id() -> str:
    for env_var in ("GOOGLE_CLOUD_PROJECT", "GCP_PROJECT_ID"):
        value = os.getenv(env_var, "").strip()
        if value and value not in {"your-gcp-project-id", "[your-project-id]"}:
            return value
    return ""


def _has_gcp_stt_credentials() -> bool:
    inline = os.getenv("GOOGLE_APPLICATION_CREDENTIALS_JSON", "").strip()
    if inline:
        try:
            json.loads(inline)
            return True
        except json.JSONDecodeError:
            return False

    path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
    if path and path not in {"/path/to/service-account.json", "changeme"}:
        return True

    # Application Default Credentials (gcloud auth application-default login)
    return True


def resolve_stt_provider(requested: str | None = None) -> str:
    """Determine which streaming STT provider to use."""
    normalized = normalize_provider_name(requested or os.getenv("ASR_PROVIDER", "auto"))

    if normalized in {"gemini", "google", "google-ai", "gemini-live", "live"}:
        raise AuthError(
            "Provider 'gemini' uses Gemini Live, not Cloud Speech-to-Text. "
            "Use resolve_live_provider() or set ASR_PROVIDER=gemini_live.",
            code="invalid_provider",
        )

    if normalized == "auto":
        project_id = _resolve_project_id()
        if project_id and _has_gcp_stt_credentials():
            return "google_cloud_stt"
        raise AuthError(
            "No Cloud Speech-to-Text credentials found. Set GOOGLE_CLOUD_PROJECT and "
            "GOOGLE_APPLICATION_CREDENTIALS (or run gcloud auth application-default login).",
            code="missing_credentials",
        )

    if normalized == "google_cloud_stt":
        if not _resolve_project_id():
            raise AuthError(
                "Missing GCP project. Set GOOGLE_CLOUD_PROJECT or GCP_PROJECT_ID.",
                code="missing_project",
            )
        return normalized

    raise AuthError(f"Unknown STT provider '{normalized}'", code="invalid_provider")

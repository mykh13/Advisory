"""Provider profile registry for embedding models."""

from __future__ import annotations

import logging
import threading
from typing import Any
from urllib.parse import quote, urlencode

from RAG.model_registry.types import EmbeddingProviderProfile, EmbeddingRequestConfig

logger = logging.getLogger(__name__)

_REGISTRY: dict[str, EmbeddingProviderProfile] = {}
_ALIASES: dict[str, str] = {}
_lock = threading.Lock()
_discovered = False

_API_MODE_ENDPOINTS: dict[str, str] = {
    "embed_content": "embedContent",
    "batch_embed_contents": "batchEmbedContents",
}


def register_provider(profile: EmbeddingProviderProfile) -> None:
    """Register an embedding provider profile by canonical name and aliases."""
    if not isinstance(profile, EmbeddingProviderProfile):
        raise TypeError(
            f"register_provider() expects an EmbeddingProviderProfile instance, "
            f"got {type(profile).__name__}"
        )
    if not profile.name.strip():
        raise ValueError("EmbeddingProviderProfile.name must be non-empty")

    with _lock:
        _REGISTRY[profile.name] = profile
        for alias in profile.aliases:
            _ALIASES[alias] = profile.name


def get_provider_profile(name: str) -> EmbeddingProviderProfile | None:
    """Look up a provider profile by canonical name or alias."""
    if not _discovered:
        _discover_builtin_providers()
    canonical = _ALIASES.get(name, name)
    return _REGISTRY.get(canonical)


def list_providers() -> list[EmbeddingProviderProfile]:
    """Return all registered embedding provider profiles."""
    if not _discovered:
        _discover_builtin_providers()
    with _lock:
        seen: set[int] = set()
        result: list[EmbeddingProviderProfile] = []
        for profile in _REGISTRY.values():
            pid = id(profile)
            if pid not in seen:
                seen.add(pid)
                result.append(profile)
    return sorted(result, key=lambda p: p.name)


def _normalize_model_resource(model: str) -> str:
    model = model.strip()
    if model.startswith("models/"):
        return model
    return f"models/{model}"


def build_embed_url(
    profile: EmbeddingProviderProfile,
    *,
    model: str,
    api_mode: str = "embed_content",
    api_key: str = "",
    base_url: str | None = None,
) -> str:
    """Build a provider embedding HTTP URL with auth query params."""
    endpoint = _API_MODE_ENDPOINTS.get(api_mode)
    if endpoint is None:
        raise ValueError(f"Unsupported embedding api_mode '{api_mode}'")

    base = (base_url or profile.base_url).rstrip("/")
    model_id = model.removeprefix("models/")
    path = f"{base}/models/{quote(model_id, safe='')}:{endpoint}"

    if profile.auth_type == "api_key_query" and api_key:
        return f"{path}?{urlencode({'key': api_key})}"

    return path


def build_embed_request(
    *,
    provider_id: str,
    model: str,
    api_key: str,
    api_key_source: str,
    api_mode: str = "embed_content",
    base_url: str | None = None,
    texts: list[str] | None = None,
    task_type: str | None = None,
    output_dimensionality: int | None = None,
    model_cfg: dict[str, Any] | None = None,
) -> EmbeddingRequestConfig:
    """Build HTTP request config for embedContent or batchEmbedContents."""
    profile = get_provider_profile(provider_id)
    if profile is None:
        raise ValueError(f"Unknown embedding provider '{provider_id}'")

    model_cfg = model_cfg or {}
    resolved_texts = texts or list(model_cfg.get("texts") or [])
    if not resolved_texts:
        raise ValueError("At least one text input is required for embedding requests")

    resolved_task_type = task_type or str(model_cfg.get("task_type") or "").strip()
    resolved_dims = output_dimensionality
    if resolved_dims is None and model_cfg.get("output_dimensionality") is not None:
        resolved_dims = int(model_cfg["output_dimensionality"])

    model_resource = _normalize_model_resource(model)
    url = build_embed_url(
        profile,
        model=model,
        api_mode=api_mode,
        api_key=api_key,
        base_url=base_url,
    )

    if api_mode == "embed_content":
        body: dict[str, Any] = {
            "model": model_resource,
            "content": {"parts": [{"text": resolved_texts[0]}]},
        }
        if resolved_task_type:
            body["taskType"] = resolved_task_type
        if resolved_dims is not None:
            body["outputDimensionality"] = resolved_dims
    elif api_mode == "batch_embed_contents":
        requests: list[dict[str, Any]] = []
        for text in resolved_texts:
            item: dict[str, Any] = {
                "model": model_resource,
                "content": {"parts": [{"text": text}]},
            }
            if resolved_task_type:
                item["taskType"] = resolved_task_type
            if resolved_dims is not None:
                item["outputDimensionality"] = resolved_dims
            requests.append(item)
        body = {"requests": requests}
    else:
        raise ValueError(f"Unsupported embedding api_mode '{api_mode}'")

    return EmbeddingRequestConfig(
        url=url,
        body=body,
        auth_type=profile.auth_type,
        api_key=api_key,
        api_key_source=api_key_source,
        provider=provider_id,
        model=model,
        api_mode=api_mode,
    )


def _discover_builtin_providers() -> None:
    """Import built-in provider modules so they self-register."""
    global _discovered
    if _discovered:
        return
    _discovered = True

    try:
        __import__("RAG.model_registry.providers.gemini")
    except ImportError as exc:
        logger.warning("Failed to import gemini embedding provider: %s", exc)


def _reset_for_tests() -> None:
    """Clear the registry. Test-only."""
    global _discovered
    with _lock:
        _REGISTRY.clear()
        _ALIASES.clear()
    _discovered = False

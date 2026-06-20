"""Runtime resolution for embedding calls — credentials, URLs, request config."""

from __future__ import annotations

import os
from typing import Any

from RAG.model_registry.auth_registry import (
    AUTH_REGISTRY,
    AuthError,
    normalize_provider_name,
    resolve_embedding_provider,
)
from RAG.model_registry.metadata import get_embedding_model_capabilities, lookup_embedding_model
from RAG.model_registry.provider_registry import build_embed_request, get_provider_profile
from RAG.model_registry.types import EmbeddingRequestConfig, EmbeddingRuntimeConfig


def _getenv(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _has_usable_secret(value: str | None) -> bool:
    if not value or not isinstance(value, str):
        return False
    cleaned = value.strip()
    if len(cleaned) < 4:
        return False
    return cleaned.lower() not in {"changeme", "placeholder", "your_api_key"}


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
        env_url = _getenv(config.base_url_env_var)
        if env_url:
            return env_url.rstrip("/")

    profile = get_provider_profile(provider_id)
    if profile and profile.base_url:
        return profile.base_url.rstrip("/")

    if config:
        return config.default_base_url.rstrip("/")

    return ""


def _resolve_api_mode(
    provider_id: str,
    *,
    model_cfg: dict[str, Any] | None = None,
    batch: bool = False,
) -> str:
    model_cfg = model_cfg or {}

    cfg_mode = str(model_cfg.get("api_mode") or "").strip()
    if cfg_mode:
        return cfg_mode

    if batch:
        return "batch_embed_contents"

    profile = get_provider_profile(provider_id)
    if profile and profile.api_mode:
        return profile.api_mode

    return "embed_content"


def _resolve_target_model(
    provider_id: str,
    target_model: str | None,
    *,
    model_cfg: dict[str, Any] | None = None,
) -> str:
    model_cfg = model_cfg or {}
    cfg_model = str(model_cfg.get("model") or "").strip()
    if cfg_model:
        return cfg_model

    if target_model:
        return target_model.strip()

    profile = get_provider_profile(provider_id)
    if profile and profile.default_models:
        return profile.default_models[0]

    raise AuthError(
        "No embedding model specified and no provider default available",
        code="missing_model",
    )


def resolve_embedding_runtime(
    *,
    requested: str | None = None,
    explicit_api_key: str | None = None,
    explicit_base_url: str | None = None,
    target_model: str | None = None,
    model_cfg: dict[str, Any] | None = None,
    task_type: str | None = None,
    output_dimensionality: int | None = None,
    batch: bool = False,
) -> EmbeddingRuntimeConfig:
    """Resolve full runtime config for an embedding call."""
    requested_provider = normalize_provider_name(requested)
    provider_id = resolve_embedding_provider(
        requested_provider,
        explicit_api_key=explicit_api_key,
    )

    if explicit_api_key:
        api_key = explicit_api_key.strip()
        source = "explicit"
    else:
        api_key, source = _resolve_api_key(provider_id)
        if not api_key:
            raise AuthError(
                f"No credentials found for provider '{provider_id}'",
                code="missing_credentials",
            )

    model = _resolve_target_model(provider_id, target_model, model_cfg=model_cfg)
    base_url = _resolve_base_url(
        provider_id,
        explicit_base_url=explicit_base_url,
        model_cfg=model_cfg,
    )
    api_mode = _resolve_api_mode(provider_id, model_cfg=model_cfg, batch=batch)

    model_cfg = model_cfg or {}
    resolved_task_type = task_type or str(model_cfg.get("task_type") or "").strip()
    resolved_dims = output_dimensionality
    if resolved_dims is None and model_cfg.get("output_dimensionality") is not None:
        resolved_dims = int(model_cfg["output_dimensionality"])

    _ = get_embedding_model_capabilities(provider_id, model)

    return EmbeddingRuntimeConfig(
        provider=provider_id,
        api_mode=api_mode,
        api_key=api_key,
        source=source,
        model=model,
        base_url=base_url,
        task_type=resolved_task_type,
        output_dimensionality=resolved_dims,
        requested_provider=requested_provider,
    )


def build_embedding_request(
    runtime: EmbeddingRuntimeConfig,
    *,
    texts: list[str] | None = None,
    model_cfg: dict[str, Any] | None = None,
) -> EmbeddingRequestConfig:
    """Build HTTP request config from a resolved embedding runtime."""
    return build_embed_request(
        provider_id=runtime.provider,
        model=runtime.model,
        api_key=runtime.api_key,
        api_key_source=runtime.source,
        api_mode=runtime.api_mode,
        base_url=runtime.base_url or None,
        texts=texts,
        task_type=runtime.task_type or None,
        output_dimensionality=runtime.output_dimensionality,
        model_cfg=model_cfg,
    )

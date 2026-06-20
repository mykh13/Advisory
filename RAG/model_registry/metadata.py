"""Embedding model metadata catalog — bundled snapshot with lookup helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from RAG.model_registry.types import EmbeddingModelInfo

PROVIDER_TO_CATALOG: dict[str, str] = {
    "gemini": "gemini",
    "google": "gemini",
    "google-ai": "gemini",
    "gemini-embeddings": "gemini",
    "embeddings": "gemini",
}

_BUNDLED_PATH = Path(__file__).resolve().parent / "data" / "bundled_embedding_models.json"
_catalog_cache: dict[str, Any] | None = None


def _load_catalog() -> dict[str, Any]:
    global _catalog_cache
    if _catalog_cache is not None:
        return _catalog_cache
    with _BUNDLED_PATH.open(encoding="utf-8") as handle:
        _catalog_cache = json.load(handle)
    return _catalog_cache


def _parse_embedding_model_info(
    provider_id: str,
    model_id: str,
    raw: dict[str, Any],
) -> EmbeddingModelInfo:
    modalities = raw.get("modalities") if isinstance(raw.get("modalities"), dict) else {}
    limit = raw.get("limit") if isinstance(raw.get("limit"), dict) else {}

    return EmbeddingModelInfo(
        id=model_id,
        name=str(raw.get("name") or model_id),
        family=str(raw.get("family") or ""),
        provider_id=provider_id,
        dimensions=int(raw.get("dimensions") or 3072),
        max_tokens=int(limit.get("input") or 0),
        input_modalities=tuple(modalities.get("input") or ()),
        supported_task_types=tuple(raw.get("task_types") or ()),
        status=str(raw.get("status") or ""),
        release_date=str(raw.get("release_date") or ""),
        deprecation_date=str(raw.get("deprecation_date") or ""),
        notes=str(raw.get("notes") or ""),
    )


def lookup_embedding_model(provider: str, model: str) -> EmbeddingModelInfo | None:
    """Look up embedding model metadata for a provider + model pair."""
    catalog_id = PROVIDER_TO_CATALOG.get(provider.strip().lower())
    if not catalog_id:
        return None

    catalog = _load_catalog()
    provider_data = catalog.get(catalog_id)
    if not isinstance(provider_data, dict):
        return None

    models = provider_data.get("models")
    if not isinstance(models, dict):
        return None

    entry = models.get(model)
    if entry is None:
        model_lower = model.lower()
        for mid, mdata in models.items():
            if mid.lower() == model_lower:
                entry = mdata
                model = mid
                break

    if not isinstance(entry, dict):
        return None

    return _parse_embedding_model_info(catalog_id, model, entry)


def get_embedding_model_capabilities(provider: str, model: str) -> EmbeddingModelInfo | None:
    """Return full embedding model capabilities metadata."""
    return lookup_embedding_model(provider, model)


def list_embedding_models(provider: str | None = None) -> list[EmbeddingModelInfo]:
    """List bundled embedding models, optionally filtered by provider."""
    catalog = _load_catalog()
    result: list[EmbeddingModelInfo] = []

    for catalog_id, provider_data in catalog.items():
        if provider and PROVIDER_TO_CATALOG.get(provider.strip().lower(), provider) != catalog_id:
            continue
        if not isinstance(provider_data, dict):
            continue
        models = provider_data.get("models")
        if not isinstance(models, dict):
            continue
        for model_id, entry in models.items():
            if isinstance(entry, dict):
                result.append(_parse_embedding_model_info(catalog_id, model_id, entry))

    return sorted(result, key=lambda m: m.id)


def _reset_for_tests() -> None:
    """Clear in-memory catalog cache. Test-only."""
    global _catalog_cache
    _catalog_cache = None

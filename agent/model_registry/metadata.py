"""Model metadata catalog — bundled snapshot with lookup helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from agent.model_registry.types import ModelInfo

PROVIDER_TO_CATALOG: dict[str, str] = {
    "anthropic": "anthropic",
    "claude": "anthropic",
    "openai": "openai",
    "openai-codex": "openai",
    "deepseek": "deepseek",
    "openrouter": "openai",
}

_BUNDLED_PATH = Path(__file__).resolve().parent / "data" / "bundled_models.json"
_catalog_cache: dict[str, Any] | None = None


def _load_catalog() -> dict[str, Any]:
    global _catalog_cache
    if _catalog_cache is not None:
        return _catalog_cache
    with _BUNDLED_PATH.open(encoding="utf-8") as handle:
        _catalog_cache = json.load(handle)
    return _catalog_cache


def _extract_context(entry: dict[str, Any]) -> int | None:
    if not isinstance(entry, dict):
        return None
    limit = entry.get("limit")
    if not isinstance(limit, dict):
        return None
    context = limit.get("context")
    if isinstance(context, (int, float)) and context > 0:
        return int(context)
    return None


def _parse_model_info(provider_id: str, model_id: str, raw: dict[str, Any]) -> ModelInfo:
    caps = raw.get("capabilities") if isinstance(raw.get("capabilities"), dict) else {}
    modalities = raw.get("modalities") if isinstance(raw.get("modalities"), dict) else {}
    limit = raw.get("limit") if isinstance(raw.get("limit"), dict) else {}

    input_modalities = tuple(modalities.get("input") or ())
    output_modalities = tuple(modalities.get("output") or ())

    return ModelInfo(
        id=model_id,
        name=str(raw.get("name") or model_id),
        family=str(raw.get("family") or ""),
        provider_id=provider_id,
        reasoning=bool(caps.get("reasoning")),
        tool_call=bool(caps.get("tool_call")),
        attachment=bool(caps.get("attachment")),
        temperature=bool(caps.get("temperature")),
        structured_output=bool(caps.get("structured_output")),
        open_weights=bool(caps.get("open_weights")),
        input_modalities=input_modalities,
        output_modalities=output_modalities,
        context_window=int(limit.get("context") or 0),
        max_output=int(limit.get("output") or 0),
    )


def lookup_model_metadata(provider: str, model: str) -> ModelInfo | None:
    """Look up model metadata for a provider + model pair."""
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

    return _parse_model_info(catalog_id, model, entry)


def get_model_context_length(provider: str, model: str) -> int | None:
    """Return context window in tokens, or None if unknown."""
    info = lookup_model_metadata(provider, model)
    if info and info.context_window > 0:
        return info.context_window
    return None


def get_model_capabilities(provider: str, model: str) -> ModelInfo | None:
    """Return full model capabilities metadata."""
    return lookup_model_metadata(provider, model)


def _reset_for_tests() -> None:
    """Clear in-memory catalog cache. Test-only."""
    global _catalog_cache
    _catalog_cache = None

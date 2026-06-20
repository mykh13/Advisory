"""Live model metadata catalog — bundled snapshot with lookup helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from asr.model_registry.types import LiveModelInfo

PROVIDER_TO_CATALOG: dict[str, str] = {
    "gemini": "gemini",
    "google": "gemini",
    "google-ai": "gemini",
    "gemini-live": "gemini",
    "live": "gemini",
}

_BUNDLED_PATH = Path(__file__).resolve().parent / "data" / "bundled_live_models.json"
_catalog_cache: dict[str, Any] | None = None


def _load_catalog() -> dict[str, Any]:
    global _catalog_cache
    if _catalog_cache is not None:
        return _catalog_cache
    with _BUNDLED_PATH.open(encoding="utf-8") as handle:
        _catalog_cache = json.load(handle)
    return _catalog_cache


def _parse_live_model_info(provider_id: str, model_id: str, raw: dict[str, Any]) -> LiveModelInfo:
    caps = raw.get("capabilities") if isinstance(raw.get("capabilities"), dict) else {}
    modalities = raw.get("modalities") if isinstance(raw.get("modalities"), dict) else {}
    limit = raw.get("limit") if isinstance(raw.get("limit"), dict) else {}
    defaults = raw.get("defaults") if isinstance(raw.get("defaults"), dict) else {}

    input_modalities = tuple(modalities.get("input") or ())
    output_modalities = tuple(modalities.get("output") or ())
    response_modalities = tuple(defaults.get("response_modalities") or ("AUDIO",))
    voices = tuple(raw.get("voices") or ())

    return LiveModelInfo(
        id=model_id,
        name=str(raw.get("name") or model_id),
        family=str(raw.get("family") or ""),
        provider_id=provider_id,
        input_modalities=input_modalities,
        output_modalities=output_modalities,
        supports_audio_input=bool(caps.get("audio_input")),
        supports_audio_output=bool(caps.get("audio_output")),
        supports_video_input=bool(caps.get("video_input")),
        supports_text_input=bool(caps.get("text_input")),
        supports_text_output=bool(caps.get("text_output")),
        supports_function_calling=bool(caps.get("function_calling")),
        supports_transcription=bool(caps.get("transcription")),
        context_window=int(limit.get("context") or 0),
        max_output=int(limit.get("output") or 0),
        default_response_modalities=response_modalities,
        supported_voices=voices,
        default_voice=str(defaults.get("voice") or ""),
        status=str(raw.get("status") or ""),
        release_date=str(raw.get("release_date") or ""),
    )


def lookup_live_model(provider: str, model: str) -> LiveModelInfo | None:
    """Look up live model metadata for a provider + model pair."""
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

    return _parse_live_model_info(catalog_id, model, entry)


def get_live_model_capabilities(provider: str, model: str) -> LiveModelInfo | None:
    """Return full live model capabilities metadata."""
    return lookup_live_model(provider, model)


def list_live_models(provider: str | None = None) -> list[LiveModelInfo]:
    """List bundled live models, optionally filtered by provider."""
    catalog = _load_catalog()
    result: list[LiveModelInfo] = []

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
                result.append(_parse_live_model_info(catalog_id, model_id, entry))

    return sorted(result, key=lambda m: m.id)


def _reset_for_tests() -> None:
    """Clear in-memory catalog cache. Test-only."""
    global _catalog_cache
    _catalog_cache = None

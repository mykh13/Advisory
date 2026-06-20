"""Runtime resolution for Google Cloud Speech-to-Text streaming sessions."""

from __future__ import annotations

import json
import os
from typing import Any

from asr.model_registry.auth_registry import (
    AuthError,
    normalize_provider_name,
    resolve_stt_provider,
)
from asr.model_registry.provider_registry import get_provider_profile
from asr.model_registry.stt_metadata import lookup_stt_model
from asr.model_registry.types import SttRecognitionConfig, SttRuntimeConfig


def _getenv(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _getenv_bool(name: str, default: bool) -> bool:
    raw = _getenv(name).lower()
    if not raw:
        return default
    if raw in {"1", "true", "yes", "on"}:
        return True
    if raw in {"0", "false", "no", "off"}:
        return False
    return default


def _getenv_int(name: str, default: int) -> int:
    raw = _getenv(name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _parse_language_codes(raw: str, fallback: tuple[str, ...]) -> tuple[str, ...]:
    if not raw:
        return fallback
    codes = tuple(code.strip() for code in raw.split(",") if code.strip())
    return codes or fallback


def _resolve_project_id() -> str:
    for env_var in ("GOOGLE_CLOUD_PROJECT", "GCP_PROJECT_ID"):
        value = _getenv(env_var)
        if value and value not in {"your-gcp-project-id", "[your-project-id]"}:
            return value
    return ""


def _resolve_credentials_path() -> tuple[str, str]:
    inline = _getenv("GOOGLE_APPLICATION_CREDENTIALS_JSON")
    if inline:
        try:
            json.loads(inline)
        except json.JSONDecodeError as exc:
            raise AuthError(
                "GOOGLE_APPLICATION_CREDENTIALS_JSON is not valid JSON",
                code="invalid_credentials",
            ) from exc
        return inline, "google_application_credentials_json"

    path = _getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if path and path not in {"/path/to/service-account.json", "changeme"}:
        return path, "google_application_credentials"

    return "", "application_default"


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

    env_model = _getenv("GCP_STT_MODEL")
    if env_model:
        return env_model

    profile = get_provider_profile(provider_id)
    if profile and profile.default_models:
        return profile.default_models[0]

    raise AuthError("No STT model specified and no provider default available", code="missing_model")


def _build_api_endpoint(location: str, override: str) -> str:
    if override:
        return override.removeprefix("https://").removeprefix("http://").rstrip("/")
    if location in {"global", ""}:
        return "speech.googleapis.com"
    return f"{location}-speech.googleapis.com"


def _build_recognizer_resource(project_id: str, location: str, recognizer_id: str) -> str:
    recognizer = recognizer_id.strip() or "_"
    if recognizer.startswith("projects/"):
        return recognizer
    return f"projects/{project_id}/locations/{location}/recognizers/{recognizer}"


def build_stt_recognition_config(
    *,
    model: str,
    language_codes: tuple[str, ...] | list[str] | None = None,
    sample_rate_hz: int | None = None,
    encoding: str | None = None,
    interim_results: bool | None = None,
    enable_denoiser: bool | None = None,
    model_cfg: dict[str, Any] | None = None,
) -> SttRecognitionConfig:
    model_cfg = model_cfg or {}
    model_info = lookup_stt_model("google_cloud_stt", model)

    resolved_languages = language_codes
    if resolved_languages is None:
        env_languages = _parse_language_codes(
            _getenv("GCP_STT_LANGUAGE_CODES"),
            model_info.default_language_codes if model_info else ("en-US",),
        )
        cfg_languages = model_cfg.get("language_codes")
        if cfg_languages:
            resolved_languages = tuple(str(code) for code in cfg_languages)
        else:
            resolved_languages = env_languages

    resolved_sample_rate = sample_rate_hz
    if resolved_sample_rate is None:
        resolved_sample_rate = _getenv_int(
            "GCP_STT_SAMPLE_RATE_HZ",
            int(model_cfg.get("sample_rate_hz") or (model_info.default_sample_rate_hz if model_info else 16000)),
        )

    resolved_encoding = encoding or _getenv("GCP_STT_AUDIO_ENCODING") or str(
        model_cfg.get("encoding") or (model_info.default_encoding if model_info else "LINEAR16")
    )

    resolved_interim = interim_results
    if resolved_interim is None:
        resolved_interim = _getenv_bool(
            "GCP_STT_INTERIM_RESULTS",
            bool(model_cfg.get("interim_results", True)),
        )

    resolved_denoiser = enable_denoiser
    if resolved_denoiser is None:
        resolved_denoiser = _getenv_bool(
            "GCP_STT_ENABLE_DENOISER",
            bool(model_cfg.get("enable_denoiser", False)),
        )

    return SttRecognitionConfig(
        model=model,
        language_codes=tuple(resolved_languages),
        sample_rate_hz=resolved_sample_rate,
        encoding=resolved_encoding.upper(),
        interim_results=resolved_interim,
        enable_automatic_punctuation=_getenv_bool(
            "GCP_STT_ENABLE_AUTOMATIC_PUNCTUATION",
            bool(model_cfg.get("enable_automatic_punctuation", True)),
        ),
        enable_spoken_punctuation=_getenv_bool(
            "GCP_STT_ENABLE_SPOKEN_PUNCTUATION",
            bool(model_cfg.get("enable_spoken_punctuation", False)),
        ),
        enable_denoiser=resolved_denoiser,
        denoiser_snr_threshold=float(
            model_cfg.get("denoiser_snr_threshold")
            or _getenv("GCP_STT_DENOISER_SNR_THRESHOLD")
            or 20.0
        ),
    )


def resolve_stt_runtime(
    *,
    requested: str | None = None,
    target_model: str | None = None,
    model_cfg: dict[str, Any] | None = None,
) -> SttRuntimeConfig:
    """Resolve full runtime config for a Cloud Speech-to-Text streaming session."""
    requested_provider = normalize_provider_name(requested or _getenv("ASR_PROVIDER") or "auto")
    provider_id = resolve_stt_provider(requested_provider)

    project_id = _resolve_project_id()
    if not project_id:
        raise AuthError(
            "Missing GCP project. Set GOOGLE_CLOUD_PROJECT or GCP_PROJECT_ID.",
            code="missing_project",
        )

    credentials_value, credentials_source = _resolve_credentials_path()

    model = _resolve_target_model(provider_id, target_model, model_cfg=model_cfg)
    model_info = lookup_stt_model(provider_id, model)

    location = _getenv("GCP_STT_LOCATION")
    if not location:
        location = str((model_cfg or {}).get("location") or "")
    if not location:
        location = model_info.default_locations[0] if model_info else "us"

    recognizer_id = _getenv("GCP_STT_RECOGNIZER") or str((model_cfg or {}).get("recognizer") or "_")
    api_endpoint = _build_api_endpoint(location, _getenv("GCP_STT_API_ENDPOINT"))

    recognition = build_stt_recognition_config(model=model, model_cfg=model_cfg)
    profile = get_provider_profile(provider_id)
    api_mode = profile.api_mode if profile else "streaming_recognize_v2"

    return SttRuntimeConfig(
        provider=provider_id,
        api_mode=api_mode,
        project_id=project_id,
        location=location,
        model=model,
        credentials_source=credentials_source,
        credentials_value=credentials_value,
        api_endpoint=api_endpoint,
        recognizer=_build_recognizer_resource(project_id, location, recognizer_id),
        recognition=recognition,
        requested_provider=requested_provider,
    )

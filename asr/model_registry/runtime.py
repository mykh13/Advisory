"""Runtime resolution for Gemini Live sessions — credentials, URLs, setup."""

from __future__ import annotations

import os
from typing import Any

from asr.model_registry.auth_registry import (
    AUTH_REGISTRY,
    AuthError,
    normalize_provider_name,
    resolve_live_provider,
)
from asr.model_registry.metadata import get_live_model_capabilities, lookup_live_model
from asr.model_registry.provider_registry import build_ws_url, get_provider_profile
from asr.model_registry.types import ConnectionConfig, LiveRuntimeConfig, SessionConfig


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


def _resolve_ws_url(provider_id: str, *, explicit_ws_url: str | None = None) -> str:
    if explicit_ws_url:
        return explicit_ws_url.rstrip("/")

    config = AUTH_REGISTRY.get(provider_id)
    if config is None:
        return ""

    if config.ws_url_env_var:
        env_url = _getenv(config.ws_url_env_var)
        if env_url:
            return env_url.rstrip("/")

    return config.default_ws_url.rstrip("/")


def _normalize_model_resource(model: str) -> str:
    model = model.strip()
    if model.startswith("models/"):
        return model
    return f"models/{model}"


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

    raise AuthError("No live model specified and no provider default available", code="missing_model")


def build_connection_config(
    *,
    provider_id: str,
    api_key: str,
    api_key_source: str,
    model: str,
    url_style: str = "service",
    explicit_ws_url: str | None = None,
) -> ConnectionConfig:
    """Build WebSocket connection config for a live provider."""
    profile = get_provider_profile(provider_id)
    if profile is None:
        raise AuthError(f"Unknown live provider '{provider_id}'", code="invalid_provider")

    base_ws_url = _resolve_ws_url(provider_id, explicit_ws_url=explicit_ws_url)
    url = build_ws_url(
        profile,
        api_key=api_key,
        model=model,
        url_style=url_style,
        base_ws_url=base_ws_url,
    )

    return ConnectionConfig(
        url=url,
        auth_type=profile.auth_type,
        api_key=api_key,
        api_key_source=api_key_source,
        provider=provider_id,
        backend=profile.backend,
        url_style=url_style,
    )


def build_session_setup(
    *,
    model: str,
    system_instruction: str | None = None,
    response_modalities: list[str] | tuple[str, ...] | None = None,
    voice: str | None = None,
    temperature: float | None = None,
    enable_input_transcription: bool = False,
    enable_output_transcription: bool = False,
    model_cfg: dict[str, Any] | None = None,
) -> SessionConfig:
    """Build the BidiGenerateContent setup payload."""
    model_cfg = model_cfg or {}
    model_info = lookup_live_model("gemini", model)

    modalities = response_modalities
    if modalities is None:
        cfg_modalities = model_cfg.get("response_modalities")
        if cfg_modalities:
            modalities = cfg_modalities
        elif model_info:
            modalities = model_info.default_response_modalities
        else:
            modalities = ("AUDIO",)

    generation_config: dict[str, Any] = {
        "responseModalities": list(modalities),
    }

    if temperature is not None:
        generation_config["temperature"] = temperature
    elif model_cfg.get("temperature") is not None:
        generation_config["temperature"] = model_cfg["temperature"]

    selected_voice = voice or model_cfg.get("voice")
    if selected_voice is None and model_info and model_info.default_voice:
        selected_voice = model_info.default_voice

    if selected_voice and "AUDIO" in [m.upper() for m in modalities]:
        generation_config["speechConfig"] = {
            "voiceConfig": {
                "prebuiltVoiceConfig": {
                    "voiceName": selected_voice,
                }
            }
        }

    system_text = system_instruction or model_cfg.get("system_instruction")
    system_payload: dict[str, Any] | None = None
    if system_text:
        system_payload = {
            "parts": [{"text": str(system_text)}],
        }

    input_transcription = None
    if enable_input_transcription or model_cfg.get("input_audio_transcription"):
        input_transcription = {}

    output_transcription = None
    if enable_output_transcription or model_cfg.get("output_audio_transcription"):
        output_transcription = {}

    return SessionConfig(
        model=model,
        model_resource=_normalize_model_resource(model),
        generation_config=generation_config,
        system_instruction=system_payload,
        input_audio_transcription=input_transcription,
        output_audio_transcription=output_transcription,
    )


def resolve_live_runtime(
    *,
    requested: str | None = None,
    explicit_api_key: str | None = None,
    explicit_ws_url: str | None = None,
    target_model: str | None = None,
    model_cfg: dict[str, Any] | None = None,
    url_style: str = "service",
    system_instruction: str | None = None,
    response_modalities: list[str] | tuple[str, ...] | None = None,
    voice: str | None = None,
    enable_input_transcription: bool = False,
    enable_output_transcription: bool = False,
) -> LiveRuntimeConfig:
    """Resolve full runtime config for a Gemini Live session."""
    requested_provider = normalize_provider_name(requested)
    provider_id = resolve_live_provider(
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
    profile = get_provider_profile(provider_id)
    api_mode = profile.api_mode if profile else "bidi_generate_content"

    connection = build_connection_config(
        provider_id=provider_id,
        api_key=api_key,
        api_key_source=source,
        model=model,
        url_style=url_style,
        explicit_ws_url=explicit_ws_url,
    )

    session = build_session_setup(
        model=model,
        system_instruction=system_instruction,
        response_modalities=response_modalities,
        voice=voice,
        enable_input_transcription=enable_input_transcription,
        enable_output_transcription=enable_output_transcription,
        model_cfg=model_cfg,
    )

    _ = get_live_model_capabilities(provider_id, model)

    return LiveRuntimeConfig(
        provider=provider_id,
        api_mode=api_mode,
        api_key=api_key,
        source=source,
        model=model,
        connection=connection,
        session=session,
        requested_provider=requested_provider,
    )

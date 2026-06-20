"""Shared dataclasses for the ASR / Gemini Live model registry."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Tuple


@dataclass
class LiveModelInfo:
    """Metadata for a single real-time / live model."""

    id: str
    name: str
    family: str
    provider_id: str

    input_modalities: Tuple[str, ...] = ()
    output_modalities: Tuple[str, ...] = ()

    supports_audio_input: bool = False
    supports_audio_output: bool = False
    supports_video_input: bool = False
    supports_text_input: bool = False
    supports_text_output: bool = False
    supports_function_calling: bool = False
    supports_transcription: bool = False

    context_window: int = 0
    max_output: int = 0

    default_response_modalities: Tuple[str, ...] = ("AUDIO",)
    supported_voices: Tuple[str, ...] = ()
    default_voice: str = ""

    status: str = ""
    release_date: str = ""

    def supports_native_audio(self) -> bool:
        return self.supports_audio_input and self.supports_audio_output


@dataclass
class LiveProviderProfile:
    """Declarative provider behavior for live / WebSocket APIs."""

    name: str
    api_mode: str = "bidi_generate_content"
    aliases: tuple[str, ...] = ()

    display_name: str = ""
    description: str = ""
    doc_url: str = ""

    env_vars: tuple[str, ...] = ()
    base_ws_url: str = ""
    auth_type: str = "api_key_query"
    backend: str = "google_ai"

    default_models: tuple[str, ...] = ()
    default_response_modalities: tuple[str, ...] = ("AUDIO",)


@dataclass
class AuthProviderConfig:
    """Authentication configuration for a live provider."""

    id: str
    name: str
    auth_type: str
    api_key_env_vars: tuple[str, ...] = ()
    ws_url_env_var: str = ""
    default_ws_url: str = ""


@dataclass
class ConnectionConfig:
    """Resolved WebSocket connection parameters."""

    url: str
    auth_type: str
    api_key: str
    api_key_source: str
    provider: str
    backend: str = "google_ai"
    url_style: str = "service"

    def auth_query_params(self) -> dict[str, str]:
        if self.auth_type == "api_key_query" and self.api_key:
            return {"key": self.api_key}
        return {}

    def auth_headers(self) -> dict[str, str]:
        return {}


@dataclass
class SessionConfig:
    """Resolved session setup payload for BidiGenerateContent."""

    model: str
    model_resource: str
    generation_config: dict[str, Any] = field(default_factory=dict)
    system_instruction: dict[str, Any] | None = None
    realtime_input_config: dict[str, Any] | None = None
    input_audio_transcription: dict[str, Any] | None = None
    output_audio_transcription: dict[str, Any] | None = None

    def to_setup_message(self) -> dict[str, Any]:
        """Return the first client message for a Live API session."""
        setup: dict[str, Any] = {
            "model": self.model_resource,
            "generationConfig": self.generation_config,
        }
        if self.system_instruction is not None:
            setup["systemInstruction"] = self.system_instruction
        if self.realtime_input_config is not None:
            setup["realtimeInputConfig"] = self.realtime_input_config
        if self.input_audio_transcription is not None:
            setup["inputAudioTranscription"] = self.input_audio_transcription
        if self.output_audio_transcription is not None:
            setup["outputAudioTranscription"] = self.output_audio_transcription
        return {"setup": setup}


@dataclass
class LiveRuntimeConfig:
    """Resolved runtime configuration for a live session."""

    provider: str
    api_mode: str
    api_key: str
    source: str
    model: str
    connection: ConnectionConfig
    session: SessionConfig
    requested_provider: str = ""


@dataclass
class SttModelInfo:
    """Metadata for a batch/streaming Speech-to-Text model."""

    id: str
    name: str
    family: str
    provider_id: str

    supports_streaming: bool = True
    supports_batch: bool = False
    supports_sync: bool = False
    supports_diarization: bool = False
    supports_denoiser: bool = False

    default_locations: Tuple[str, ...] = ("us",)
    default_language_codes: Tuple[str, ...] = ("en-US",)
    default_sample_rate_hz: int = 16000
    default_encoding: str = "LINEAR16"

    status: str = ""
    release_date: str = ""


@dataclass
class SttRecognitionConfig:
    """Recognition settings for Cloud Speech-to-Text streaming."""

    model: str
    language_codes: Tuple[str, ...] = ("en-US",)
    sample_rate_hz: int = 16000
    encoding: str = "LINEAR16"
    interim_results: bool = True
    enable_automatic_punctuation: bool = True
    enable_spoken_punctuation: bool = False
    enable_denoiser: bool = False
    denoiser_snr_threshold: float = 20.0


@dataclass
class SttRuntimeConfig:
    """Resolved runtime configuration for Cloud Speech-to-Text."""

    provider: str
    api_mode: str
    project_id: str
    location: str
    model: str
    credentials_source: str
    credentials_value: str
    api_endpoint: str
    recognizer: str
    recognition: SttRecognitionConfig
    requested_provider: str = ""

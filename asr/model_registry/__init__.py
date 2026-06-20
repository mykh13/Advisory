"""ASR model registry — live provider profiles, metadata, runtime resolution.

Layered architecture mirroring agent/model_registry but adapted for WebSocket/live:

1. **Provider profiles** — declarative live provider behavior (``provider_registry``)
2. **Auth registry** — credential env vars and auth types (``auth_registry``)
3. **Metadata** — bundled live model catalog lookups (``metadata``)
4. **Runtime** — resolve credentials + WebSocket URL + session setup (``runtime``)
"""

from asr.model_registry.auth_registry import (
    AUTH_REGISTRY,
    AuthError,
    AuthProviderConfig,
    normalize_provider_name,
    resolve_live_provider,
    resolve_stt_provider,
)
from asr.model_registry.metadata import (
    get_live_model_capabilities,
    list_live_models,
    lookup_live_model,
)
from asr.model_registry.provider_registry import (
    get_provider_profile,
    list_providers,
    register_provider,
)
from asr.model_registry.runtime import (
    build_connection_config,
    build_session_setup,
    resolve_live_runtime,
)
from asr.model_registry.stt_metadata import list_stt_models, lookup_stt_model
from asr.model_registry.stt_runtime import build_stt_recognition_config, resolve_stt_runtime
from asr.model_registry.types import (
    ConnectionConfig,
    LiveModelInfo,
    LiveProviderProfile,
    LiveRuntimeConfig,
    SessionConfig,
    SttModelInfo,
    SttRecognitionConfig,
    SttRuntimeConfig,
)

__all__ = [
    "AUTH_REGISTRY",
    "AuthError",
    "AuthProviderConfig",
    "ConnectionConfig",
    "LiveModelInfo",
    "LiveProviderProfile",
    "LiveRuntimeConfig",
    "SessionConfig",
    "SttModelInfo",
    "SttRecognitionConfig",
    "SttRuntimeConfig",
    "build_connection_config",
    "build_session_setup",
    "build_stt_recognition_config",
    "get_live_model_capabilities",
    "get_provider_profile",
    "list_live_models",
    "list_providers",
    "list_stt_models",
    "lookup_live_model",
    "lookup_stt_model",
    "normalize_provider_name",
    "register_provider",
    "resolve_live_provider",
    "resolve_live_runtime",
    "resolve_stt_provider",
    "resolve_stt_runtime",
]

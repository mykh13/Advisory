"""Shared dataclasses for the model registry."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Tuple


@dataclass
class ModelInfo:
    """Metadata for a single model."""

    id: str
    name: str
    family: str
    provider_id: str

    reasoning: bool = False
    tool_call: bool = False
    attachment: bool = False
    temperature: bool = False
    structured_output: bool = False
    open_weights: bool = False

    input_modalities: Tuple[str, ...] = ()
    output_modalities: Tuple[str, ...] = ()

    context_window: int = 0
    max_output: int = 0
    max_input: int | None = None

    cost_input: float = 0.0
    cost_output: float = 0.0

    knowledge_cutoff: str = ""
    release_date: str = ""
    status: str = ""

    def supports_vision(self) -> bool:
        return self.attachment or "image" in self.input_modalities


@dataclass
class ProviderInfo:
    """Metadata for a provider catalog entry."""

    id: str
    name: str
    env: Tuple[str, ...]
    api: str
    doc: str = ""
    model_count: int = 0


@dataclass
class ProviderProfile:
    """Declarative provider behavior profile."""

    name: str
    api_mode: str = "chat_completions"
    aliases: tuple[str, ...] = ()

    display_name: str = ""
    description: str = ""
    signup_url: str = ""

    env_vars: tuple[str, ...] = ()
    base_url: str = ""
    models_url: str = ""
    auth_type: str = "api_key"
    supports_health_check: bool = True
    supports_vision: bool = False
    fallback_models: tuple[str, ...] = ()
    default_max_tokens: int | None = None
    default_aux_model: str = ""

    def get_hostname(self) -> str:
        if not self.base_url:
            return ""
        from urllib.parse import urlparse

        return urlparse(self.base_url).hostname or ""

    def build_extra_body(self, **context: Any) -> dict[str, Any]:
        return {}

    def build_api_kwargs_extras(
        self,
        *,
        reasoning_config: dict | None = None,
        **context: Any,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        return {}, {}


@dataclass
class AuthProviderConfig:
    """Authentication configuration for a provider."""

    id: str
    name: str
    auth_type: str
    inference_base_url: str
    api_key_env_vars: tuple[str, ...] = ()
    base_url_env_var: str = ""


@dataclass
class RuntimeConfig:
    """Resolved runtime configuration for an inference call."""

    provider: str
    api_mode: str
    base_url: str
    api_key: str
    source: str
    requested_provider: str = ""
    model: str = ""

"""Shared dataclasses for the RAG / embedding model registry."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Tuple


@dataclass
class EmbeddingModelInfo:
    """Metadata for a single embedding model."""

    id: str
    name: str
    family: str
    provider_id: str

    dimensions: int = 3072
    max_tokens: int = 0
    input_modalities: Tuple[str, ...] = ()
    supported_task_types: Tuple[str, ...] = ()

    status: str = ""
    release_date: str = ""
    deprecation_date: str = ""
    notes: str = ""


@dataclass
class EmbeddingProviderProfile:
    """Declarative provider behavior for embedding HTTP APIs."""

    name: str
    api_mode: str = "embed_content"
    aliases: tuple[str, ...] = ()

    display_name: str = ""
    description: str = ""
    doc_url: str = ""

    env_vars: tuple[str, ...] = ()
    base_url: str = ""
    auth_type: str = "api_key_query"
    backend: str = "google_ai"

    default_models: tuple[str, ...] = ()
    supported_api_modes: tuple[str, ...] = ("embed_content", "batch_embed_contents")


@dataclass
class AuthProviderConfig:
    """Authentication configuration for an embedding provider."""

    id: str
    name: str
    auth_type: str
    api_key_env_vars: tuple[str, ...] = ()
    base_url_env_var: str = ""
    default_base_url: str = ""


@dataclass
class EmbeddingRequestConfig:
    """Resolved HTTP request parameters for an embedding call."""

    url: str
    method: str = "POST"
    headers: dict[str, str] = field(default_factory=lambda: {"Content-Type": "application/json"})
    body: dict[str, Any] = field(default_factory=dict)
    auth_type: str = "api_key_query"
    api_key: str = ""
    api_key_source: str = ""
    provider: str = ""
    model: str = ""
    api_mode: str = "embed_content"


@dataclass
class EmbeddingRuntimeConfig:
    """Resolved runtime configuration for an embedding call."""

    provider: str
    api_mode: str
    api_key: str
    source: str
    model: str
    base_url: str
    task_type: str = ""
    output_dimensionality: int | None = None
    requested_provider: str = ""


@dataclass
class NormalizedEmbeddingResponse:
    """Provider-agnostic embedding response."""

    vectors: list[list[float]] = field(default_factory=list)
    dimensions: int = 0
    model: str = ""
    usage: dict[str, int] = field(default_factory=dict)

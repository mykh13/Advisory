"""RAG model registry — embedding provider profiles, metadata, runtime resolution.

Layered architecture mirroring agent/model_registry and asr/model_registry:

1. **Provider profiles** — declarative embedding provider behavior (``provider_registry``)
2. **Auth registry** — credential env vars and auth types (``auth_registry``)
3. **Metadata** — bundled embedding model catalog lookups (``metadata``)
4. **Runtime** — resolve credentials + HTTP URL + request config (``runtime``)
5. **Transports** — normalize embedContent / batchEmbedContents responses (``transports``)
"""

from RAG.model_registry.auth_registry import (
    AUTH_REGISTRY,
    AuthError,
    AuthProviderConfig,
    normalize_provider_name,
    resolve_embedding_provider,
)
from RAG.model_registry.metadata import (
    get_embedding_model_capabilities,
    list_embedding_models,
    lookup_embedding_model,
)
from RAG.model_registry.provider_registry import (
    build_embed_request,
    build_embed_url,
    get_provider_profile,
    list_providers,
    register_provider,
)
from RAG.model_registry.runtime import (
    build_embedding_request,
    resolve_embedding_runtime,
)
from RAG.model_registry.transports import (
    get_transport,
    normalize_embedding_response,
)
from RAG.model_registry.types import (
    EmbeddingModelInfo,
    EmbeddingProviderProfile,
    EmbeddingRequestConfig,
    EmbeddingRuntimeConfig,
    NormalizedEmbeddingResponse,
)

__all__ = [
    "AUTH_REGISTRY",
    "AuthError",
    "AuthProviderConfig",
    "EmbeddingModelInfo",
    "EmbeddingProviderProfile",
    "EmbeddingRequestConfig",
    "EmbeddingRuntimeConfig",
    "NormalizedEmbeddingResponse",
    "build_embed_request",
    "build_embed_url",
    "build_embedding_request",
    "get_embedding_model_capabilities",
    "get_provider_profile",
    "get_transport",
    "list_embedding_models",
    "list_providers",
    "lookup_embedding_model",
    "normalize_embedding_response",
    "normalize_provider_name",
    "register_provider",
    "resolve_embedding_provider",
    "resolve_embedding_runtime",
]

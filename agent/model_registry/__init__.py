"""Model registry — provider profiles, metadata, runtime resolution, transports.

Replicates the layered Hermes architecture in a focused module:

1. **Provider profiles** — declarative provider behavior (``provider_registry``)
2. **Auth registry** — credential env vars and auth types (``auth_registry``)
3. **Metadata** — bundled model catalog lookups (``metadata``)
4. **Runtime** — resolve credentials + api_mode + base_url (``runtime``)
5. **Transports** — api_mode → response normalizer (``transports``)
"""

from agent.model_registry.auth_registry import (
    AUTH_REGISTRY,
    AuthProviderConfig,
    normalize_provider_name,
    resolve_provider,
)
from agent.model_registry.metadata import (
    get_model_capabilities,
    get_model_context_length,
    lookup_model_metadata,
)
from agent.model_registry.provider_registry import (
    get_provider_profile,
    list_providers,
    register_provider,
)
from agent.model_registry.runtime import resolve_runtime_provider
from agent.model_registry.transports import get_transport, register_transport
from agent.model_registry.types import ModelInfo, ProviderInfo, ProviderProfile, RuntimeConfig

__all__ = [
    "AUTH_REGISTRY",
    "AuthProviderConfig",
    "ModelInfo",
    "ProviderInfo",
    "ProviderProfile",
    "RuntimeConfig",
    "get_model_capabilities",
    "get_model_context_length",
    "get_provider_profile",
    "get_transport",
    "list_providers",
    "lookup_model_metadata",
    "normalize_provider_name",
    "register_provider",
    "register_transport",
    "resolve_provider",
    "resolve_runtime_provider",
]

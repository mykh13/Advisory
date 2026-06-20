"""Transport registry — api_mode to embedding response normalizer."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from RAG.model_registry.types import NormalizedEmbeddingResponse


class EmbeddingTransport(ABC):
    api_mode: str

    @abstractmethod
    def normalize_response(
        self,
        raw_response: dict[str, Any],
        *,
        model: str = "",
    ) -> NormalizedEmbeddingResponse:
        raise NotImplementedError


class EmbedContentTransport(EmbeddingTransport):
    api_mode = "embed_content"

    def normalize_response(
        self,
        raw_response: dict[str, Any],
        *,
        model: str = "",
    ) -> NormalizedEmbeddingResponse:
        embedding = raw_response.get("embedding") or {}
        values = embedding.get("values") or []
        vector = [float(v) for v in values]
        usage = raw_response.get("usage") or {}

        return NormalizedEmbeddingResponse(
            vectors=[vector] if vector else [],
            dimensions=len(vector),
            model=model or str(raw_response.get("model") or ""),
            usage={
                "prompt_tokens": int(usage.get("promptTokenCount") or usage.get("prompt_tokens") or 0),
                "total_tokens": int(usage.get("totalTokenCount") or usage.get("total_tokens") or 0),
            },
        )


class BatchEmbedContentsTransport(EmbeddingTransport):
    api_mode = "batch_embed_contents"

    def normalize_response(
        self,
        raw_response: dict[str, Any],
        *,
        model: str = "",
    ) -> NormalizedEmbeddingResponse:
        embeddings = raw_response.get("embeddings") or []
        vectors: list[list[float]] = []
        for item in embeddings:
            if not isinstance(item, dict):
                continue
            values = item.get("values") or []
            vectors.append([float(v) for v in values])

        dimensions = len(vectors[0]) if vectors else 0
        usage = raw_response.get("usage") or {}

        return NormalizedEmbeddingResponse(
            vectors=vectors,
            dimensions=dimensions,
            model=model or str(raw_response.get("model") or ""),
            usage={
                "prompt_tokens": int(usage.get("promptTokenCount") or usage.get("prompt_tokens") or 0),
                "total_tokens": int(usage.get("totalTokenCount") or usage.get("total_tokens") or 0),
            },
        )


_REGISTRY: dict[str, type[EmbeddingTransport]] = {}
_discovered = False


def register_transport(api_mode: str, transport_cls: type[EmbeddingTransport]) -> None:
    _REGISTRY[api_mode] = transport_cls


def get_transport(api_mode: str) -> EmbeddingTransport | None:
    global _discovered
    if not _discovered:
        _discover_transports()
    cls = _REGISTRY.get(api_mode)
    if cls is None:
        _discover_transports()
        cls = _REGISTRY.get(api_mode)
    if cls is None:
        return None
    return cls()


def normalize_embedding_response(
    api_mode: str,
    raw_response: dict[str, Any],
    *,
    model: str = "",
) -> NormalizedEmbeddingResponse:
    """Normalize a provider response using the transport for api_mode."""
    transport = get_transport(api_mode)
    if transport is None:
        raise ValueError(f"No transport registered for api_mode '{api_mode}'")
    return transport.normalize_response(raw_response, model=model)


def _discover_transports() -> None:
    global _discovered
    _discovered = True
    register_transport("embed_content", EmbedContentTransport)
    register_transport("batch_embed_contents", BatchEmbedContentsTransport)


def _reset_for_tests() -> None:
    global _discovered
    _REGISTRY.clear()
    _discovered = False

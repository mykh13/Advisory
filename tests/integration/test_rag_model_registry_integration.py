"""Integrated tests for the RAG / Gemini embedding model registry."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from RAG.model_registry import (
    AUTH_REGISTRY,
    AuthError,
    build_embed_request,
    build_embed_url,
    build_embedding_request,
    get_embedding_model_capabilities,
    get_provider_profile,
    get_transport,
    list_embedding_models,
    list_providers,
    lookup_embedding_model,
    normalize_embedding_response,
    normalize_provider_name,
    resolve_embedding_provider,
    resolve_embedding_runtime,
)
from RAG.model_registry.metadata import _reset_for_tests as reset_metadata
from RAG.model_registry.provider_registry import _reset_for_tests as reset_providers
from RAG.model_registry.transports import _reset_for_tests as reset_transports


def _reload_builtin_providers() -> None:
    import importlib

    import RAG.model_registry.providers.gemini as gemini_mod

    importlib.reload(gemini_mod)


class RagModelRegistryIntegrationTestCase(unittest.TestCase):
    def setUp(self) -> None:
        reset_providers()
        reset_metadata()
        reset_transports()
        _reload_builtin_providers()

    def tearDown(self) -> None:
        for key in list(os.environ.keys()):
            if (
                key.endswith("_API_KEY")
                or key.endswith("_BASE_URL")
                or key == "GOOGLE_API_KEY"
            ):
                os.environ.pop(key, None)


class TestEmbeddingProviderRegistryIntegration(RagModelRegistryIntegrationTestCase):
    def test_builtin_providers_discovered(self):
        names = {profile.name for profile in list_providers()}
        self.assertEqual(names, {"gemini"})

    def test_alias_resolution(self):
        self.assertIsNotNone(get_provider_profile("google"))
        self.assertEqual(get_provider_profile("google").name, "gemini")
        self.assertEqual(get_provider_profile("gemini-embeddings").name, "gemini")

    def test_auth_registry_covers_builtin_providers(self):
        for profile in list_providers():
            self.assertIn(profile.name, AUTH_REGISTRY)


class TestEmbeddingMetadataIntegration(RagModelRegistryIntegrationTestCase):
    def test_gemini_embedding_2_lookup(self):
        info = lookup_embedding_model("gemini", "gemini-embedding-2")
        self.assertIsNotNone(info)
        self.assertEqual(info.dimensions, 3072)
        self.assertEqual(info.max_tokens, 8192)
        self.assertIn("text", info.input_modalities)
        self.assertIn("RETRIEVAL_DOCUMENT", info.supported_task_types)

    def test_deprecated_model_metadata(self):
        info = lookup_embedding_model("gemini", "gemini-embedding-001")
        self.assertIsNotNone(info)
        self.assertEqual(info.status, "deprecated")
        self.assertEqual(info.deprecation_date, "2026-07")

    def test_list_embedding_models(self):
        models = list_embedding_models("gemini")
        self.assertGreaterEqual(len(models), 2)
        ids = {m.id for m in models}
        self.assertIn("gemini-embedding-2", ids)
        self.assertIn("gemini-embedding-001", ids)

    def test_unknown_provider_returns_none(self):
        self.assertIsNone(lookup_embedding_model("unknown-vendor", "some-model"))


class TestEmbedUrlAndRequestIntegration(RagModelRegistryIntegrationTestCase):
    def test_embed_content_url_with_api_key(self):
        profile = get_provider_profile("gemini")
        url = build_embed_url(
            profile,
            model="gemini-embedding-2",
            api_mode="embed_content",
            api_key="test-gemini-key-12345",
        )

        parsed = urlparse(url)
        self.assertEqual(parsed.scheme, "https")
        self.assertIn("models/gemini-embedding-2:embedContent", parsed.path)
        query = parse_qs(parsed.query)
        self.assertEqual(query["key"], ["test-gemini-key-12345"])

    def test_batch_embed_contents_url(self):
        profile = get_provider_profile("gemini")
        url = build_embed_url(
            profile,
            model="gemini-embedding-2",
            api_mode="batch_embed_contents",
            api_key="test-gemini-key-12345",
        )
        self.assertIn("models/gemini-embedding-2:batchEmbedContents", url)

    def test_build_embed_request_single(self):
        request = build_embed_request(
            provider_id="gemini",
            model="gemini-embedding-2",
            api_key="test-gemini-key-12345",
            api_key_source="explicit",
            texts=["Hello world"],
            task_type="RETRIEVAL_DOCUMENT",
            output_dimensionality=768,
        )

        self.assertEqual(request.api_mode, "embed_content")
        self.assertEqual(request.body["model"], "models/gemini-embedding-2")
        self.assertEqual(request.body["content"]["parts"][0]["text"], "Hello world")
        self.assertEqual(request.body["taskType"], "RETRIEVAL_DOCUMENT")
        self.assertEqual(request.body["outputDimensionality"], 768)

    def test_build_embed_request_batch(self):
        request = build_embed_request(
            provider_id="gemini",
            model="gemini-embedding-2",
            api_key="test-gemini-key-12345",
            api_key_source="explicit",
            api_mode="batch_embed_contents",
            texts=["query one", "query two"],
            task_type="RETRIEVAL_QUERY",
        )

        self.assertEqual(request.api_mode, "batch_embed_contents")
        self.assertEqual(len(request.body["requests"]), 2)
        self.assertEqual(request.body["requests"][0]["taskType"], "RETRIEVAL_QUERY")

    @patch.dict(
        os.environ,
        {"GEMINI_EMBEDDING_BASE_URL": "https://custom.example.com/v1beta"},
        clear=False,
    )
    def test_custom_base_url_from_env(self):
        runtime = resolve_embedding_runtime(
            requested="gemini",
            explicit_api_key="test-gemini-key-12345",
        )
        self.assertEqual(runtime.base_url, "https://custom.example.com/v1beta")


class TestEmbeddingRuntimeResolutionIntegration(RagModelRegistryIntegrationTestCase):
    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-gemini-key-12345"}, clear=False)
    def test_gemini_runtime_from_env(self):
        runtime = resolve_embedding_runtime(
            requested="gemini",
            target_model="gemini-embedding-2",
            task_type="RETRIEVAL_DOCUMENT",
            output_dimensionality=1536,
        )

        self.assertEqual(runtime.provider, "gemini")
        self.assertEqual(runtime.api_mode, "embed_content")
        self.assertEqual(runtime.api_key, "test-gemini-key-12345")
        self.assertEqual(runtime.source, "gemini_api_key")
        self.assertEqual(runtime.model, "gemini-embedding-2")
        self.assertEqual(runtime.base_url, "https://generativelanguage.googleapis.com/v1beta")
        self.assertEqual(runtime.task_type, "RETRIEVAL_DOCUMENT")
        self.assertEqual(runtime.output_dimensionality, 1536)

    @patch.dict(os.environ, {"GOOGLE_API_KEY": "test-google-key-12345"}, clear=True)
    def test_google_api_key_alias(self):
        self.assertEqual(resolve_embedding_provider("auto"), "gemini")
        runtime = resolve_embedding_runtime(requested="auto")
        self.assertEqual(runtime.api_key, "test-google-key-12345")
        self.assertEqual(runtime.source, "google_api_key")
        self.assertEqual(runtime.model, "gemini-embedding-2")

    def test_explicit_api_key_override(self):
        runtime = resolve_embedding_runtime(
            requested="gemini",
            explicit_api_key="explicit-embed-key",
            target_model="gemini-embedding-2",
        )
        self.assertEqual(runtime.api_key, "explicit-embed-key")
        self.assertEqual(runtime.source, "explicit")

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_credentials_raises(self):
        with self.assertRaises(AuthError):
            resolve_embedding_runtime(requested="gemini")

    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-gemini-key-12345"}, clear=False)
    def test_runtime_to_request_end_to_end(self):
        runtime = resolve_embedding_runtime(
            requested="google",
            target_model="gemini-embedding-2",
            task_type="SEMANTIC_SIMILARITY",
            batch=True,
        )
        request = build_embedding_request(
            runtime,
            texts=["first", "second"],
        )

        self.assertEqual(runtime.api_mode, "batch_embed_contents")
        self.assertIn("batchEmbedContents", request.url)
        self.assertEqual(len(request.body["requests"]), 2)
        info = get_embedding_model_capabilities(runtime.provider, runtime.model)
        self.assertIsNotNone(info)


class TestEmbeddingTransportIntegration(RagModelRegistryIntegrationTestCase):
    def test_embed_content_transport_normalizes_gemini_shape(self):
        transport = get_transport("embed_content")
        self.assertIsNotNone(transport)

        normalized = transport.normalize_response(
            {
                "embedding": {"values": [0.1, 0.2, 0.3]},
                "usage": {"promptTokenCount": 5, "totalTokenCount": 5},
            },
            model="gemini-embedding-2",
        )

        self.assertEqual(len(normalized.vectors), 1)
        self.assertEqual(normalized.dimensions, 3)
        self.assertEqual(normalized.model, "gemini-embedding-2")
        self.assertEqual(normalized.usage["total_tokens"], 5)

    def test_batch_embed_contents_transport(self):
        transport = get_transport("batch_embed_contents")
        self.assertIsNotNone(transport)

        normalized = transport.normalize_response(
            {
                "embeddings": [
                    {"values": [1.0, 2.0]},
                    {"values": [3.0, 4.0]},
                ],
            },
            model="gemini-embedding-2",
        )

        self.assertEqual(len(normalized.vectors), 2)
        self.assertEqual(normalized.dimensions, 2)

    def test_normalize_embedding_response_helper(self):
        normalized = normalize_embedding_response(
            "embed_content",
            {"embedding": {"values": [0.5, 0.6]}},
            model="gemini-embedding-2",
        )
        self.assertEqual(normalized.vectors[0], [0.5, 0.6])


class TestProviderNameNormalization(RagModelRegistryIntegrationTestCase):
    def test_normalize_provider_name(self):
        cases = [
            ("google", "gemini"),
            ("gemini-embeddings", "gemini"),
            ("auto", "auto"),
            ("Gemini", "gemini"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(normalize_provider_name(raw), expected)


if __name__ == "__main__":
    unittest.main()

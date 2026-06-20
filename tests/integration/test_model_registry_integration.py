"""Integrated tests for the model registry across providers."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from agent.model_registry import (
    get_model_capabilities,
    get_model_context_length,
    get_provider_profile,
    get_transport,
    list_providers,
    lookup_model_metadata,
    normalize_provider_name,
    resolve_provider,
    resolve_runtime_provider,
)
from agent.model_registry.auth_registry import AUTH_REGISTRY, AuthError
from agent.model_registry.metadata import _reset_for_tests as reset_metadata
from agent.model_registry.provider_registry import _reset_for_tests as reset_providers
from agent.model_registry.transports import _reset_for_tests as reset_transports


def _reload_builtin_providers() -> None:
    import importlib

    import agent.model_registry.providers.anthropic as anthropic_mod
    import agent.model_registry.providers.custom as custom_mod
    import agent.model_registry.providers.deepseek as deepseek_mod
    import agent.model_registry.providers.openai as openai_mod

    for module in (anthropic_mod, custom_mod, deepseek_mod, openai_mod):
        importlib.reload(module)


class ModelRegistryIntegrationTestCase(unittest.TestCase):
    def setUp(self) -> None:
        reset_providers()
        reset_metadata()
        reset_transports()
        _reload_builtin_providers()

    def tearDown(self) -> None:
        for key in list(os.environ.keys()):
            if key.endswith("_API_KEY") or key.endswith("_BASE_URL"):
                os.environ.pop(key, None)


class TestProviderRegistryIntegration(ModelRegistryIntegrationTestCase):
    def test_builtin_providers_discovered(self):
        names = {profile.name for profile in list_providers()}
        self.assertEqual(names, {"anthropic", "custom", "deepseek", "openai"})

    def test_alias_resolution(self):
        self.assertIsNotNone(get_provider_profile("claude"))
        self.assertEqual(get_provider_profile("claude").name, "anthropic")
        self.assertEqual(get_provider_profile("ollama").name, "custom")

    def test_auth_registry_covers_builtin_providers(self):
        for profile in list_providers():
            if profile.name == "custom":
                continue
            self.assertIn(profile.name, AUTH_REGISTRY)


class TestMetadataIntegration(ModelRegistryIntegrationTestCase):
    def test_anthropic_context_lookup(self):
        ctx = get_model_context_length("anthropic", "claude-sonnet-4-6")
        self.assertEqual(ctx, 1_000_000)

    def test_openai_capabilities(self):
        info = get_model_capabilities("openai", "gpt-5.4")
        self.assertIsNotNone(info)
        self.assertTrue(info.reasoning)
        self.assertTrue(info.tool_call)
        self.assertTrue(info.supports_vision())

    def test_deepseek_metadata(self):
        info = lookup_model_metadata("deepseek", "deepseek-chat")
        self.assertIsNotNone(info)
        self.assertEqual(info.context_window, 128_000)
        self.assertTrue(info.tool_call)

    def test_unknown_provider_returns_none(self):
        self.assertIsNone(lookup_model_metadata("unknown-vendor", "some-model"))


class TestRuntimeResolutionIntegration(ModelRegistryIntegrationTestCase):
    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-ant-test-key-12345"}, clear=False)
    def test_anthropic_runtime_from_env(self):
        runtime = resolve_runtime_provider(requested="anthropic")

        self.assertEqual(runtime.provider, "anthropic")
        self.assertEqual(runtime.api_mode, "anthropic_messages")
        self.assertEqual(runtime.base_url, "https://api.anthropic.com")
        self.assertEqual(runtime.api_key, "sk-ant-test-key-12345")
        self.assertEqual(runtime.source, "anthropic_api_key")

    def test_openai_runtime_with_explicit_override(self):
        runtime = resolve_runtime_provider(
            requested="openai",
            explicit_api_key="sk-openai-explicit",
            explicit_base_url="https://proxy.example.com/v1/",
        )

        self.assertEqual(runtime.provider, "openai")
        self.assertEqual(runtime.api_mode, "chat_completions")
        self.assertEqual(runtime.base_url, "https://proxy.example.com/v1")
        self.assertEqual(runtime.api_key, "sk-openai-explicit")
        self.assertEqual(runtime.source, "explicit")

    def test_custom_local_runtime(self):
        runtime = resolve_runtime_provider(
            requested="ollama",
            model_cfg={"base_url": "http://127.0.0.1:11434/v1"},
            target_model="llama3.2",
        )

        self.assertEqual(runtime.provider, "custom")
        self.assertEqual(runtime.api_mode, "chat_completions")
        self.assertEqual(runtime.base_url, "http://127.0.0.1:11434/v1")
        self.assertEqual(runtime.model, "llama3.2")

    @patch.dict(os.environ, {"DEEPSEEK_API_KEY": "sk-deepseek-test-key"}, clear=False)
    def test_deepseek_runtime_from_env(self):
        runtime = resolve_runtime_provider(requested="deepseek")

        self.assertEqual(runtime.provider, "deepseek")
        self.assertEqual(runtime.api_mode, "chat_completions")
        self.assertEqual(runtime.base_url, "https://api.deepseek.com/v1")

    @patch.dict(os.environ, {"OPENAI_API_KEY": "sk-openai-auto"}, clear=True)
    def test_auto_provider_picks_first_available_key(self):
        self.assertEqual(resolve_provider("auto"), "openai")

        runtime = resolve_runtime_provider(requested="auto")
        self.assertEqual(runtime.provider, "openai")
        self.assertEqual(runtime.api_key, "sk-openai-auto")

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_credentials_raises(self):
        with self.assertRaises(AuthError):
            resolve_runtime_provider(requested="anthropic")

    def test_anthropic_proxy_detects_api_mode(self):
        runtime = resolve_runtime_provider(
            requested="anthropic",
            explicit_api_key="proxy-key",
            explicit_base_url="https://proxy.example.com/anthropic",
        )
        self.assertEqual(runtime.api_mode, "anthropic_messages")


class TestTransportIntegration(ModelRegistryIntegrationTestCase):
    def test_chat_completions_transport_normalizes_openai_shape(self):
        transport = get_transport("chat_completions")
        self.assertIsNotNone(transport)

        normalized = transport.normalize_response(
            {
                "choices": [
                    {
                        "message": {
                            "content": "Hello",
                            "tool_calls": [{"id": "call_1", "type": "function"}],
                        },
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            }
        )

        self.assertEqual(normalized.content, "Hello")
        self.assertEqual(len(normalized.tool_calls), 1)
        self.assertEqual(normalized.usage["total_tokens"], 15)

    def test_anthropic_transport_normalizes_messages_shape(self):
        transport = get_transport("anthropic_messages")
        self.assertIsNotNone(transport)

        normalized = transport.normalize_response(
            {
                "content": [
                    {"type": "text", "text": "Hi there"},
                    {"type": "tool_use", "id": "toolu_1", "name": "search"},
                ],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 12, "output_tokens": 4},
            }
        )

        self.assertEqual(normalized.content, "Hi there")
        self.assertEqual(len(normalized.tool_calls), 1)
        self.assertEqual(normalized.usage["total_tokens"], 16)

    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-ant-test"}, clear=False)
    def test_runtime_to_transport_end_to_end(self):
        runtime = resolve_runtime_provider(
            requested="anthropic",
            target_model="claude-sonnet-4-6",
        )
        transport = get_transport(runtime.api_mode)
        metadata = get_model_capabilities(runtime.provider, "claude-sonnet-4-6")

        self.assertIsNotNone(transport)
        self.assertIsNotNone(metadata)
        self.assertEqual(metadata.context_window, 1_000_000)
        self.assertEqual(runtime.api_mode, "anthropic_messages")


class TestProviderNameNormalization(ModelRegistryIntegrationTestCase):
    def test_normalize_provider_name(self):
        cases = [
            ("claude", "anthropic"),
            ("Claude", "anthropic"),
            ("ollama", "custom"),
            ("auto", "auto"),
            ("deepseek", "deepseek"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(normalize_provider_name(raw), expected)


if __name__ == "__main__":
    unittest.main()

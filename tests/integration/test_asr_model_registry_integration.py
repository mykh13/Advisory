"""Integrated tests for the ASR / Gemini Live model registry."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from asr.model_registry import (
    AUTH_REGISTRY,
    AuthError,
    build_connection_config,
    build_session_setup,
    build_stt_recognition_config,
    get_live_model_capabilities,
    get_provider_profile,
    list_live_models,
    list_providers,
    list_stt_models,
    lookup_live_model,
    lookup_stt_model,
    normalize_provider_name,
    resolve_live_provider,
    resolve_live_runtime,
    resolve_stt_provider,
    resolve_stt_runtime,
)
from asr.model_registry.metadata import _reset_for_tests as reset_metadata
from asr.model_registry.provider_registry import _reset_for_tests as reset_providers
from asr.model_registry.stt_metadata import _reset_for_tests as reset_stt_metadata


def _reload_builtin_providers() -> None:
    import importlib

    import asr.model_registry.providers.gemini as gemini_mod
    import asr.model_registry.providers.google_cloud_stt as gcp_mod

    importlib.reload(gemini_mod)
    importlib.reload(gcp_mod)


class AsrModelRegistryIntegrationTestCase(unittest.TestCase):
    def setUp(self) -> None:
        reset_providers()
        reset_metadata()
        reset_stt_metadata()
        _reload_builtin_providers()

    def tearDown(self) -> None:
        for key in list(os.environ.keys()):
            if (
                key.endswith("_API_KEY")
                or key.endswith("_WS_URL")
                or key.startswith("GCP_")
                or key.startswith("GOOGLE_")
                or key in {"ASR_PROVIDER"}
            ):
                os.environ.pop(key, None)


class TestLiveProviderRegistryIntegration(AsrModelRegistryIntegrationTestCase):
    def test_builtin_providers_discovered(self):
        names = {profile.name for profile in list_providers()}
        self.assertEqual(names, {"gemini", "google_cloud_stt"})

    def test_alias_resolution(self):
        self.assertIsNotNone(get_provider_profile("google"))
        self.assertEqual(get_provider_profile("google").name, "gemini")
        self.assertEqual(get_provider_profile("gemini-live").name, "gemini")

    def test_auth_registry_covers_builtin_providers(self):
        for profile in list_providers():
            self.assertIn(profile.name, AUTH_REGISTRY)


class TestLiveMetadataIntegration(AsrModelRegistryIntegrationTestCase):
    def test_gemini_native_audio_lookup(self):
        info = lookup_live_model("gemini", "gemini-2.5-flash-native-audio-preview-12-2025")
        self.assertIsNotNone(info)
        self.assertTrue(info.supports_native_audio())
        self.assertIn("audio", info.input_modalities)
        self.assertEqual(info.context_window, 131_072)

    def test_list_live_models(self):
        models = list_live_models("gemini")
        self.assertGreaterEqual(len(models), 3)
        ids = {m.id for m in models}
        self.assertIn("gemini-2.5-flash-native-audio-preview-12-2025", ids)

    def test_voice_metadata(self):
        info = get_live_model_capabilities("gemini", "gemini-2.5-flash-native-audio-preview-12-2025")
        self.assertIsNotNone(info)
        self.assertIn("Aoede", info.supported_voices)
        self.assertEqual(info.default_voice, "Aoede")

    def test_unknown_provider_returns_none(self):
        self.assertIsNone(lookup_live_model("unknown-vendor", "some-model"))


class TestConnectionConfigIntegration(AsrModelRegistryIntegrationTestCase):
    def test_service_style_ws_url_with_api_key(self):
        connection = build_connection_config(
            provider_id="gemini",
            api_key="test-gemini-key-12345",
            api_key_source="gemini_api_key",
            model="gemini-2.5-flash-native-audio-preview-12-2025",
            url_style="service",
        )

        parsed = urlparse(connection.url)
        self.assertEqual(parsed.scheme, "wss")
        self.assertIn("BidiGenerateContent", parsed.path)
        query = parse_qs(parsed.query)
        self.assertEqual(query["key"], ["test-gemini-key-12345"])
        self.assertEqual(connection.auth_type, "api_key_query")

    def test_model_style_ws_url(self):
        connection = build_connection_config(
            provider_id="gemini",
            api_key="test-gemini-key-12345",
            api_key_source="explicit",
            model="gemini-2.5-flash-native-audio-preview-12-2025",
            url_style="model",
        )

        parsed = urlparse(connection.url)
        self.assertIn(
            "models/gemini-2.5-flash-native-audio-preview-12-2025:BidiGenerateContent",
            connection.url,
        )
        query = parse_qs(parsed.query)
        self.assertEqual(query["key"], ["test-gemini-key-12345"])
        self.assertEqual(query["alt"], ["ws"])

    @patch.dict(
        os.environ,
        {"GEMINI_LIVE_WS_URL": "wss://custom.example.com/live"},
        clear=False,
    )
    def test_custom_ws_url_from_env(self):
        connection = build_connection_config(
            provider_id="gemini",
            api_key="test-gemini-key-12345",
            api_key_source="gemini_api_key",
            model="gemini-2.5-flash-native-audio-preview-12-2025",
        )
        self.assertTrue(connection.url.startswith("wss://custom.example.com/live"))


class TestSessionSetupIntegration(AsrModelRegistryIntegrationTestCase):
    def test_build_session_setup_defaults(self):
        session = build_session_setup(
            model="gemini-2.5-flash-native-audio-preview-12-2025",
            system_instruction="You are a helpful voice assistant.",
        )

        self.assertEqual(
            session.model_resource,
            "models/gemini-2.5-flash-native-audio-preview-12-2025",
        )
        self.assertEqual(session.generation_config["responseModalities"], ["AUDIO"])
        self.assertEqual(
            session.generation_config["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"][
                "voiceName"
            ],
            "Aoede",
        )

        setup = session.to_setup_message()
        self.assertIn("setup", setup)
        self.assertEqual(setup["setup"]["model"], session.model_resource)
        self.assertEqual(
            setup["setup"]["systemInstruction"]["parts"][0]["text"],
            "You are a helpful voice assistant.",
        )

    def test_build_session_setup_text_only(self):
        session = build_session_setup(
            model="gemini-2.5-flash-native-audio-preview-12-2025",
            response_modalities=["TEXT"],
        )
        self.assertEqual(session.generation_config["responseModalities"], ["TEXT"])
        self.assertNotIn("speechConfig", session.generation_config)

    def test_build_session_setup_with_transcription(self):
        session = build_session_setup(
            model="gemini-2.5-flash-native-audio-preview-12-2025",
            enable_input_transcription=True,
            enable_output_transcription=True,
        )
        self.assertEqual(session.input_audio_transcription, {})
        self.assertEqual(session.output_audio_transcription, {})


class TestLiveRuntimeResolutionIntegration(AsrModelRegistryIntegrationTestCase):
    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-gemini-key-12345"}, clear=False)
    def test_gemini_runtime_from_env(self):
        runtime = resolve_live_runtime(
            requested="gemini",
            target_model="gemini-2.5-flash-native-audio-preview-12-2025",
            system_instruction="Respond concisely.",
            voice="Kore",
        )

        self.assertEqual(runtime.provider, "gemini")
        self.assertEqual(runtime.api_mode, "bidi_generate_content")
        self.assertEqual(runtime.api_key, "test-gemini-key-12345")
        self.assertEqual(runtime.source, "gemini_api_key")
        self.assertEqual(runtime.model, "gemini-2.5-flash-native-audio-preview-12-2025")
        self.assertIn("key=test-gemini-key-12345", runtime.connection.url)
        self.assertEqual(
            runtime.session.generation_config["speechConfig"]["voiceConfig"][
                "prebuiltVoiceConfig"
            ]["voiceName"],
            "Kore",
        )

    @patch.dict(os.environ, {"GOOGLE_API_KEY": "test-google-key-12345"}, clear=True)
    def test_google_api_key_alias(self):
        self.assertEqual(resolve_live_provider("auto"), "gemini")
        runtime = resolve_live_runtime(requested="auto")
        self.assertEqual(runtime.api_key, "test-google-key-12345")
        self.assertEqual(runtime.source, "google_api_key")

    def test_explicit_api_key_override(self):
        runtime = resolve_live_runtime(
            requested="gemini",
            explicit_api_key="explicit-live-key",
            target_model="gemini-3.1-flash-live-preview",
        )
        self.assertEqual(runtime.api_key, "explicit-live-key")
        self.assertEqual(runtime.source, "explicit")

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_credentials_raises(self):
        with self.assertRaises(AuthError):
            resolve_live_runtime(requested="gemini")

    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-gemini-key-12345"}, clear=False)
    def test_runtime_setup_message_end_to_end(self):
        runtime = resolve_live_runtime(
            requested="gemini-live",
            target_model="gemini-2.5-flash-native-audio-preview-12-2025",
            system_instruction="You are an ASR assistant.",
        )
        setup = runtime.session.to_setup_message()

        self.assertIn("setup", setup)
        self.assertTrue(runtime.connection.url.startswith("wss://"))
        self.assertEqual(setup["setup"]["generationConfig"]["responseModalities"], ["AUDIO"])


class TestSttMetadataIntegration(AsrModelRegistryIntegrationTestCase):
    def test_chirp_3_lookup(self):
        info = lookup_stt_model("google_cloud_stt", "chirp_3")
        self.assertIsNotNone(info)
        self.assertTrue(info.supports_streaming)
        self.assertIn("us", info.default_locations)

    def test_list_stt_models(self):
        models = list_stt_models("google_cloud_stt")
        self.assertGreaterEqual(len(models), 2)
        ids = {m.id for m in models}
        self.assertIn("chirp_3", ids)


class TestSttRuntimeResolutionIntegration(AsrModelRegistryIntegrationTestCase):
    @patch.dict(
        os.environ,
        {
            "GOOGLE_CLOUD_PROJECT": "demo-project",
            "GCP_STT_LOCATION": "us",
            "GCP_STT_MODEL": "chirp_3",
            "GCP_STT_LANGUAGE_CODES": "en-US",
        },
        clear=True,
    )
    def test_gcp_stt_runtime_from_env(self):
        runtime = resolve_stt_runtime(requested="gcp_stt")

        self.assertEqual(runtime.provider, "google_cloud_stt")
        self.assertEqual(runtime.project_id, "demo-project")
        self.assertEqual(runtime.location, "us")
        self.assertEqual(runtime.model, "chirp_3")
        self.assertEqual(runtime.api_endpoint, "us-speech.googleapis.com")
        self.assertEqual(
            runtime.recognizer,
            "projects/demo-project/locations/us/recognizers/_",
        )
        self.assertEqual(runtime.recognition.language_codes, ("en-US",))
        self.assertEqual(runtime.recognition.sample_rate_hz, 16000)

    @patch.dict(os.environ, {"GOOGLE_CLOUD_PROJECT": "demo-project"}, clear=True)
    def test_resolve_stt_provider_auto(self):
        self.assertEqual(resolve_stt_provider("auto"), "google_cloud_stt")

    def test_build_stt_recognition_config(self):
        config = build_stt_recognition_config(model="chirp_2", language_codes=["en-GB"])
        self.assertEqual(config.model, "chirp_2")
        self.assertEqual(config.language_codes, ("en-GB",))


class TestProviderNameNormalization(AsrModelRegistryIntegrationTestCase):
    def test_normalize_provider_name(self):
        cases = [
            ("google", "gemini"),
            ("gemini-live", "gemini"),
            ("gemini_live", "gemini"),
            ("gcp_stt", "google_cloud_stt"),
            ("auto", "auto"),
            ("Gemini", "gemini"),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(normalize_provider_name(raw), expected)


if __name__ == "__main__":
    unittest.main()

from asr.model_registry.provider_registry import register_provider
from asr.model_registry.types import LiveProviderProfile

gemini = LiveProviderProfile(
    name="gemini",
    aliases=("google", "google-ai", "gemini-live", "live"),
    api_mode="bidi_generate_content",
    display_name="Google Gemini Live",
    description="Gemini Multimodal Live API (BidiGenerateContent over WebSocket)",
    doc_url="https://ai.google.dev/api/live",
    env_vars=("GEMINI_API_KEY", "GOOGLE_API_KEY"),
    base_ws_url=(
        "wss://generativelanguage.googleapis.com/ws/"
        "google.ai.generativelanguage.v1beta.GenerativeService."
        "BidiGenerateContent"
    ),
    auth_type="api_key_query",
    backend="google_ai",
    default_models=(
        "gemini-3.1-flash-live-preview",
        "gemini-2.5-flash-native-audio-preview-12-2025",
        "gemini-2.5-flash-native-audio-preview-09-2025",
    ),
    default_response_modalities=("AUDIO",),
)

register_provider(gemini)

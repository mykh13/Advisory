from asr.model_registry.provider_registry import register_provider
from asr.model_registry.types import LiveProviderProfile

google_cloud_stt = LiveProviderProfile(
    name="google_cloud_stt",
    aliases=("gcp_stt", "google-stt", "cloud-stt", "speech-to-text"),
    api_mode="streaming_recognize_v2",
    display_name="Google Cloud Speech-to-Text",
    description="Cloud Speech-to-Text API v2 streaming recognition (Chirp models)",
    doc_url="https://cloud.google.com/speech-to-text/v2/docs/streaming-recognize",
    env_vars=(
        "GOOGLE_CLOUD_PROJECT",
        "GCP_PROJECT_ID",
        "GOOGLE_APPLICATION_CREDENTIALS",
        "GCP_STT_LOCATION",
        "GCP_STT_MODEL",
        "GCP_STT_LANGUAGE_CODES",
    ),
    auth_type="application_default_credentials",
    backend="google_cloud",
    default_models=("chirp_3", "chirp_2", "long"),
    default_response_modalities=(),
)

register_provider(google_cloud_stt)

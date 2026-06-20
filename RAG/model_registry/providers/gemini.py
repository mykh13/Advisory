from RAG.model_registry.provider_registry import register_provider
from RAG.model_registry.types import EmbeddingProviderProfile

gemini = EmbeddingProviderProfile(
    name="gemini",
    aliases=("google", "google-ai", "gemini-embeddings", "embeddings"),
    api_mode="embed_content",
    display_name="Google Gemini Embeddings",
    description="Gemini embedding models via embedContent / batchEmbedContents HTTP API",
    doc_url="https://ai.google.dev/api/embeddings",
    env_vars=("GEMINI_API_KEY", "GOOGLE_API_KEY"),
    base_url="https://generativelanguage.googleapis.com/v1beta",
    auth_type="api_key_query",
    backend="google_ai",
    default_models=("gemini-embedding-2",),
    supported_api_modes=("embed_content", "batch_embed_contents"),
)

register_provider(gemini)

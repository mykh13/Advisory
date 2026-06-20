from agent.model_registry.provider_registry import register_provider
from agent.model_registry.types import ProviderProfile

openai = ProviderProfile(
    name="openai",
    aliases=("gpt",),
    api_mode="chat_completions",
    display_name="OpenAI",
    description="OpenAI Chat Completions API",
    env_vars=("OPENAI_API_KEY",),
    base_url="https://api.openai.com/v1",
    auth_type="api_key",
    supports_vision=True,
    fallback_models=("gpt-4.1", "gpt-5.4"),
)

register_provider(openai)

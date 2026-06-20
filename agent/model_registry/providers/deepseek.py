from agent.model_registry.provider_registry import register_provider
from agent.model_registry.types import ProviderProfile

deepseek = ProviderProfile(
    name="deepseek",
    aliases=("deepseek-chat",),
    api_mode="chat_completions",
    display_name="DeepSeek",
    description="DeepSeek OpenAI-compatible API",
    env_vars=("DEEPSEEK_API_KEY",),
    base_url="https://api.deepseek.com/v1",
    fallback_models=("deepseek-chat", "deepseek-reasoner"),
    default_aux_model="deepseek-chat",
)

register_provider(deepseek)

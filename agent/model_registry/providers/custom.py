from agent.model_registry.provider_registry import register_provider
from agent.model_registry.types import ProviderProfile

custom = ProviderProfile(
    name="custom",
    aliases=("ollama", "local", "vllm", "llamacpp", "llama.cpp", "llama-cpp"),
    api_mode="chat_completions",
    display_name="Custom / Local",
    description="OpenAI-compatible local or custom endpoint",
    env_vars=(),
    base_url="",
    default_max_tokens=65536,
)

register_provider(custom)

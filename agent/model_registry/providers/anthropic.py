from agent.model_registry.provider_registry import register_provider
from agent.model_registry.types import ProviderProfile

anthropic = ProviderProfile(
    name="anthropic",
    aliases=("claude", "claude-code"),
    api_mode="anthropic_messages",
    display_name="Anthropic",
    description="Native Anthropic Messages API",
    env_vars=("ANTHROPIC_API_KEY", "ANTHROPIC_TOKEN"),
    base_url="https://api.anthropic.com",
    auth_type="api_key",
    supports_vision=True,
    fallback_models=(
        "claude-sonnet-4-6",
        "claude-haiku-4-5-20251001",
    ),
    default_aux_model="claude-haiku-4-5-20251001",
)

register_provider(anthropic)

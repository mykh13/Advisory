"""LLM wrapper over the agent model registry.

Resolves the runtime provider via ``agent.model_registry`` and calls an
OpenAI-compatible ``/chat/completions`` endpoint. We drive Gemini through its
OpenAI-compatibility layer (the ``custom`` provider path), so the existing
``ChatCompletionsTransport`` normalizes the response with no registry changes.

Dependency-light on purpose: stdlib ``urllib`` for HTTP (no openai/httpx), and
pydantic only for the structured-output helper. Mirrors the reference agent's
``LLM`` class but registry-backed instead of hard-coded to the OpenAI SDK.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any

from agent.model_registry import get_transport, resolve_runtime_provider

# Gemini's OpenAI-compatible surface — works with chat_completions + tools.
DEFAULT_GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"


class LLMError(RuntimeError):
    pass


@dataclass
class LLMResult:
    content: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    finish_reason: str = ""
    usage: dict[str, int] = field(default_factory=dict)
    raw_message: dict[str, Any] = field(default_factory=dict)  # the assistant message, OpenAI shape


class LLM:
    """Thin OpenAI-compatible chat client, pointed by the registry."""

    def __init__(
        self,
        *,
        provider: str = "custom",
        model: str = DEFAULT_GEMINI_MODEL,
        api_key: str | None = None,
        base_url: str | None = None,
        temperature: float = 0.0,
        timeout: float = 60.0,
    ) -> None:
        if base_url is None and provider == "custom":
            base_url = DEFAULT_GEMINI_BASE_URL
        self.runtime = resolve_runtime_provider(
            requested=provider,
            explicit_api_key=api_key,
            explicit_base_url=base_url,
            target_model=model,
        )
        self.model = model or self.runtime.model
        self.temperature = temperature
        self.timeout = timeout
        self.transport = get_transport(self.runtime.api_mode)
        if self.transport is None:
            raise LLMError(f"No transport for api_mode {self.runtime.api_mode!r}")

    @classmethod
    def from_env(cls, **overrides: Any) -> "LLM":
        """Build from env — LLM_PROVIDER / LLM_MODEL / LLM_BASE_URL, provider-aware keys."""
        import os

        from agent._env import load_env

        load_env()
        provider = overrides.pop("provider", None) or os.getenv("LLM_PROVIDER", "custom")
        model = overrides.pop("model", None) or os.getenv("LLM_MODEL", DEFAULT_GEMINI_MODEL)

        api_key = overrides.pop("api_key", None)
        if api_key is None and provider == "custom":
            api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

        if "base_url" not in overrides:
            env_base = os.getenv("LLM_BASE_URL", "").strip()
            if env_base:
                overrides["base_url"] = env_base
            elif provider == "custom":
                overrides["base_url"] = DEFAULT_GEMINI_BASE_URL

        return cls(provider=provider, model=model, api_key=api_key, **overrides)

    # ------------------------------------------------------------------ #
    def create(
        self,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        response_format: dict[str, Any] | None = None,
    ) -> LLMResult:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        if response_format:
            payload["response_format"] = response_format

        raw = self._post("/chat/completions", payload)
        norm = self.transport.normalize_response(raw)
        choices = raw.get("choices") or [{}]
        assistant_msg = choices[0].get("message") or {}
        return LLMResult(
            content=norm.content,
            tool_calls=list(norm.tool_calls),
            finish_reason=norm.finish_reason,
            usage=norm.usage,
            raw_message=assistant_msg,
        )

    def complete_structured(
        self,
        messages: list[dict[str, Any]],
        *,
        schema: type,
        schema_name: str = "Output",
    ) -> Any:
        """Return an instance of a pydantic model via JSON structured output.

        Uses OpenAI-style ``response_format=json_schema`` (supported by Gemini's
        compat layer). Falls back to brace-matching the content if the provider
        ignores the schema. Raises ``LLMError`` on unparseable output.
        """
        json_schema = schema.model_json_schema()
        response_format = {
            "type": "json_schema",
            "json_schema": {"name": schema_name, "schema": json_schema, "strict": True},
        }
        try:
            result = self.create(messages, response_format=response_format)
            text = result.content
        except LLMError:
            # Some gateways reject json_schema — retry as plain JSON request.
            result = self.create(messages)
            text = result.content

        data = _extract_json_object(text)
        if data is None:
            raise LLMError(f"Could not parse structured output from: {text[:200]!r}")
        return schema.model_validate(data)

    # ------------------------------------------------------------------ #
    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        url = self.runtime.base_url.rstrip("/") + path
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.runtime.api_key}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")
            raise LLMError(f"HTTP {exc.code} from {url}: {detail[:300]}") from exc
        except urllib.error.URLError as exc:
            raise LLMError(f"Network error calling {url}: {exc.reason}") from exc


def _extract_json_object(text: str) -> dict[str, Any] | None:
    """Pull the first JSON object out of a model reply (handles ``` fences)."""
    if not text:
        return None
    cleaned = text.strip()
    for fence in ("```json", "```"):
        cleaned = cleaned.replace(fence, "")
    cleaned = cleaned.strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    start = cleaned.find("{")
    while start != -1:
        depth = 0
        for i in range(start, len(cleaned)):
            if cleaned[i] == "{":
                depth += 1
            elif cleaned[i] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(cleaned[start : i + 1])
                    except json.JSONDecodeError:
                        break
        start = cleaned.find("{", start + 1)
    return None

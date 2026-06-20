"""Transport registry — api_mode to response normalizer."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class NormalizedResponse:
    content: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    finish_reason: str = ""
    usage: dict[str, int] = field(default_factory=dict)


class Transport(ABC):
    api_mode: str

    @abstractmethod
    def normalize_response(self, raw_response: dict[str, Any]) -> NormalizedResponse:
        raise NotImplementedError


class ChatCompletionsTransport(Transport):
    api_mode = "chat_completions"

    def normalize_response(self, raw_response: dict[str, Any]) -> NormalizedResponse:
        choices = raw_response.get("choices") or []
        if not choices:
            return NormalizedResponse()

        message = choices[0].get("message") or {}
        usage = raw_response.get("usage") or {}
        return NormalizedResponse(
            content=str(message.get("content") or ""),
            tool_calls=list(message.get("tool_calls") or []),
            finish_reason=str(choices[0].get("finish_reason") or ""),
            usage={
                "prompt_tokens": int(usage.get("prompt_tokens") or 0),
                "completion_tokens": int(usage.get("completion_tokens") or 0),
                "total_tokens": int(usage.get("total_tokens") or 0),
            },
        )


class AnthropicMessagesTransport(Transport):
    api_mode = "anthropic_messages"

    def normalize_response(self, raw_response: dict[str, Any]) -> NormalizedResponse:
        content_blocks = raw_response.get("content") or []
        text_parts: list[str] = []
        tool_calls: list[dict[str, Any]] = []

        for block in content_blocks:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text":
                text_parts.append(str(block.get("text") or ""))
            elif block.get("type") == "tool_use":
                tool_calls.append(block)

        usage = raw_response.get("usage") or {}
        return NormalizedResponse(
            content="".join(text_parts),
            tool_calls=tool_calls,
            finish_reason=str(raw_response.get("stop_reason") or ""),
            usage={
                "prompt_tokens": int(usage.get("input_tokens") or 0),
                "completion_tokens": int(usage.get("output_tokens") or 0),
                "total_tokens": int(usage.get("input_tokens") or 0)
                + int(usage.get("output_tokens") or 0),
            },
        )


class CodexResponsesTransport(Transport):
    api_mode = "codex_responses"

    def normalize_response(self, raw_response: dict[str, Any]) -> NormalizedResponse:
        output = raw_response.get("output") or []
        text_parts: list[str] = []
        for item in output:
            if isinstance(item, dict) and item.get("type") == "message":
                for part in item.get("content") or []:
                    if isinstance(part, dict) and part.get("type") == "output_text":
                        text_parts.append(str(part.get("text") or ""))

        usage = raw_response.get("usage") or {}
        return NormalizedResponse(
            content="".join(text_parts),
            finish_reason=str(raw_response.get("status") or ""),
            usage={
                "prompt_tokens": int(usage.get("input_tokens") or 0),
                "completion_tokens": int(usage.get("output_tokens") or 0),
                "total_tokens": int(usage.get("total_tokens") or 0),
            },
        )


_REGISTRY: dict[str, type[Transport]] = {}
_discovered = False


def register_transport(api_mode: str, transport_cls: type[Transport]) -> None:
    _REGISTRY[api_mode] = transport_cls


def get_transport(api_mode: str) -> Transport | None:
    global _discovered
    if not _discovered:
        _discover_transports()
    cls = _REGISTRY.get(api_mode)
    if cls is None:
        _discover_transports()
        cls = _REGISTRY.get(api_mode)
    if cls is None:
        return None
    return cls()


def _discover_transports() -> None:
    global _discovered
    _discovered = True
    register_transport("chat_completions", ChatCompletionsTransport)
    register_transport("anthropic_messages", AnthropicMessagesTransport)
    register_transport("codex_responses", CodexResponsesTransport)


def _reset_for_tests() -> None:
    global _discovered
    _REGISTRY.clear()
    _discovered = False

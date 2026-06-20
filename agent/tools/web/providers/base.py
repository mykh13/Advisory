"""Web search provider ABC."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from agent.tools.web.config import WebToolsConfig


class WebSearchProvider(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def is_available(self, config: WebToolsConfig) -> bool:
        raise NotImplementedError

    @abstractmethod
    def search(self, query: str, *, limit: int, config: WebToolsConfig) -> dict[str, Any]:
        raise NotImplementedError

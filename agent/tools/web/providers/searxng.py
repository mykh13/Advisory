"""SearXNG JSON search provider (OpenClaw-compatible)."""
from __future__ import annotations

import json
import time
import urllib.parse
from typing import Any

from agent.tools.web.config import WebToolsConfig
from agent.tools.web.guarded_fetch import GuardedFetchError, guarded_fetch
from agent.tools.web.providers.base import WebSearchProvider
from agent.tools.web.ssrf import validate_url


class SearXNGProvider(WebSearchProvider):
    @property
    def name(self) -> str:
        return "searxng"

    def is_available(self, config: WebToolsConfig) -> bool:
        return bool(config.searxng_base_url)

    def search(self, query: str, *, limit: int, config: WebToolsConfig) -> dict[str, Any]:
        base = config.searxng_base_url.rstrip("/")
        if not base:
            return {"success": False, "error": "SEARXNG_BASE_URL is not set", "provider": self.name}

        allow_self_hosted = False
        try:
            validate_url(base, allow_private=True)
            allow_self_hosted = base.startswith("http://")
        except Exception as exc:
            return {"success": False, "error": str(exc), "provider": self.name}

        started = time.time()
        params = {"q": query, "format": "json", "pageno": "1"}
        url = f"{base}/search?{urllib.parse.urlencode(params)}"
        try:
            response = guarded_fetch(
                url,
                timeout_seconds=config.search_timeout_seconds,
                max_bytes=1_000_000,
                max_redirects=3,
                allow_private=True,
                allow_self_hosted_http=allow_self_hosted,
                headers={"Accept": "application/json"},
            )
        except GuardedFetchError as exc:
            return {"success": False, "error": str(exc), "provider": self.name}

        try:
            payload = json.loads(response["body"].decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            return {"success": False, "error": "SearXNG returned invalid JSON", "provider": self.name}

        raw_results = payload.get("results") if isinstance(payload, dict) else []
        if not isinstance(raw_results, list):
            raw_results = []

        sorted_results = sorted(
            [r for r in raw_results if isinstance(r, dict)],
            key=lambda r: float(r.get("score", 0) or 0),
            reverse=True,
        )[:limit]

        results = []
        for idx, item in enumerate(sorted_results):
            url_val = str(item.get("url") or "")
            title = str(item.get("title") or "")
            if not url_val or not title:
                continue
            results.append(
                {
                    "title": title,
                    "url": url_val,
                    "snippet": str(item.get("content") or ""),
                    "position": idx + 1,
                }
            )

        return {
            "success": True,
            "provider": self.name,
            "query": query,
            "count": len(results),
            "took_ms": int((time.time() - started) * 1000),
            "external_content": {"untrusted": True, "source": "web_search", "provider": self.name},
            "results": results,
        }

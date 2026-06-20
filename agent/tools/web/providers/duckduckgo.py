"""DuckDuckGo HTML search provider (OpenClaw-compatible)."""
from __future__ import annotations

import re
import time
import urllib.parse
from typing import Any

from agent.tools.web.config import WebToolsConfig
from agent.tools.web.guarded_fetch import GuardedFetchError, guarded_fetch
from agent.tools.web.providers.base import WebSearchProvider

DDG_HTML_ENDPOINT = "https://html.duckduckgo.com/html"
DDG_SAFE_SEARCH_PARAM = {"strict": "1", "moderate": "-1", "off": "-2"}


def decode_html_entities(text: str) -> str:
    return (
        text.replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
        .replace("&#39;", "'")
        .replace("&nbsp;", " ")
    )


def decode_ddg_url(raw_url: str) -> str:
    try:
        normalized = raw_url if not raw_url.startswith("//") else f"https:{raw_url}"
        parsed = urllib.parse.urlparse(normalized)
        uddg = urllib.parse.parse_qs(parsed.query).get("uddg", [None])[0]
        if uddg:
            return urllib.parse.unquote(uddg)
    except Exception:
        pass
    return raw_url


def is_bot_challenge(html: str) -> bool:
    if re.search(r'class="[^"]*\bresult__a\b[^"]*"', html):
        return False
    return bool(re.search(r"g-recaptcha|are you a human|id=\"challenge-form\"|name=\"challenge\"", html, re.I))


def parse_duckduckgo_html(html: str) -> list[dict[str, str]]:
    results: list[dict[str, str]] = []
    result_regex = re.compile(
        r'<a\b(?=[^>]*\bclass="[^"]*\bresult__a\b[^"]*")([^>]*)>([\s\S]*?)</a>',
        re.I,
    )
    snippet_regex = re.compile(
        r'<a\b(?=[^>]*\bclass="[^"]*\bresult__snippet\b[^"]*")[^>]*>([\s\S]*?)</a>',
        re.I,
    )
    for match in result_regex.finditer(html):
        attrs, raw_title = match.group(1) or "", match.group(2) or ""
        href_match = re.search(r'\bhref="([^"]*)"', attrs, re.I)
        raw_url = href_match.group(1) if href_match else ""
        trailing = html[match.end() :]
        next_match = result_regex.search(trailing)
        scoped = trailing[: next_match.start()] if next_match else trailing
        snippet_match = snippet_regex.search(scoped)
        raw_snippet = snippet_match.group(1) if snippet_match else ""
        title = decode_html_entities(re.sub(r"<[^>]+>", " ", raw_title)).strip()
        url = decode_ddg_url(decode_html_entities(raw_url))
        snippet = decode_html_entities(re.sub(r"<[^>]+>", " ", raw_snippet)).strip()
        if title and url:
            results.append({"title": title, "url": url, "snippet": snippet})
    return results


class DuckDuckGoProvider(WebSearchProvider):
    @property
    def name(self) -> str:
        return "duckduckgo"

    def is_available(self, config: WebToolsConfig) -> bool:
        return True

    def search(self, query: str, *, limit: int, config: WebToolsConfig) -> dict[str, Any]:
        started = time.time()
        params = {"q": query}
        if config.ddg_region:
            params["kl"] = config.ddg_region
        safe = config.ddg_safe_search if config.ddg_safe_search in DDG_SAFE_SEARCH_PARAM else "moderate"
        params["kp"] = DDG_SAFE_SEARCH_PARAM[safe]
        url = f"{DDG_HTML_ENDPOINT}?{urllib.parse.urlencode(params)}"
        try:
            response = guarded_fetch(
                url,
                timeout_seconds=config.search_timeout_seconds,
                max_bytes=1_000_000,
                max_redirects=3,
            )
        except GuardedFetchError as exc:
            return {"success": False, "error": str(exc), "provider": self.name}

        html = response["body"].decode("utf-8", errors="replace")
        if is_bot_challenge(html):
            return {
                "success": False,
                "error": "DuckDuckGo returned a bot-detection challenge.",
                "provider": self.name,
            }

        parsed = parse_duckduckgo_html(html)[:limit]
        return {
            "success": True,
            "provider": self.name,
            "query": query,
            "count": len(parsed),
            "took_ms": int((time.time() - started) * 1000),
            "external_content": {"untrusted": True, "source": "web_search", "provider": self.name},
            "results": [
                {
                    "title": item["title"],
                    "url": item["url"],
                    "snippet": item["snippet"],
                    "position": idx + 1,
                }
                for idx, item in enumerate(parsed)
            ],
        }

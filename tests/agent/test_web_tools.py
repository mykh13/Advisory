"""Unit tests for OpenClaw-style OSS web tools."""
from __future__ import annotations

import json
import os
import unittest
from unittest.mock import patch

from agent.tools.web.config import WebToolsConfig
from agent.tools.web.extract import extract_readable_content, truncate_text
from agent.tools.web_fetch import _needs_browser_fallback, fetch
from agent.tools.web.providers.duckduckgo import (
    decode_ddg_url,
    is_bot_challenge,
    parse_duckduckgo_html,
)
from agent.tools.web.providers.runtime import resolve_candidates, run_web_search
from agent.tools.web.providers.searxng import SearXNGProvider
from agent.tools.web.ssrf import SsrFBlockedError, validate_url


SAMPLE_DDG_HTML = """
<html><body>
<a class="result__a" href="https://duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fpage">Example Title</a>
<a class="result__snippet">Example snippet text</a>
<a class="result__a" href="https://example.org/direct">Direct Link</a>
</body></html>
"""

SAMPLE_SEARXNG_JSON = json.dumps(
    {
        "results": [
            {"title": "First", "url": "https://a.test", "content": "Alpha", "score": 2.0},
            {"title": "Second", "url": "https://b.test", "content": "Beta", "score": 1.0},
        ]
    }
).encode("utf-8")


class DuckDuckGoParserTests(unittest.TestCase):
    def test_decode_ddg_url(self) -> None:
        raw = "https://duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fpage"
        self.assertEqual(decode_ddg_url(raw), "https://example.com/page")

    def test_parse_html(self) -> None:
        results = parse_duckduckgo_html(SAMPLE_DDG_HTML)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["title"], "Example Title")
        self.assertEqual(results[0]["url"], "https://example.com/page")
        self.assertEqual(results[0]["snippet"], "Example snippet text")

    def test_bot_challenge(self) -> None:
        self.assertFalse(is_bot_challenge(SAMPLE_DDG_HTML))
        self.assertTrue(is_bot_challenge('<html><form id="challenge-form"></form></html>'))


class SsrFTests(unittest.TestCase):
    def test_blocks_metadata_host(self) -> None:
        with self.assertRaises(SsrFBlockedError):
            validate_url("http://metadata.google.internal/computeMetadata/v1/")

    def test_allows_private_when_requested(self) -> None:
        validate_url("http://127.0.0.1:8080/search", allow_private=True)


class ExtractTests(unittest.TestCase):
    def test_basic_html_extract(self) -> None:
        html = "<html><head><title>Hello</title></head><body><p>Body text</p></body></html>"
        result = extract_readable_content(html, url="https://example.com", use_readability=False)
        self.assertIn("Body text", result["content"])
        self.assertEqual(result["extractor"], "basic-html")

    def test_truncate(self) -> None:
        text, truncated = truncate_text("abcdef", 4)
        self.assertTrue(truncated)
        self.assertEqual(text, "a...")


class ProviderRuntimeTests(unittest.TestCase):
    def test_auto_prefers_searxng(self) -> None:
        cfg = WebToolsConfig(searxng_base_url="http://127.0.0.1:8080", search_provider="auto")
        names = [p.name for p in resolve_candidates(cfg)]
        self.assertEqual(names[0], "searxng")

    @patch("agent.tools.web.providers.duckduckgo.guarded_fetch")
    def test_run_web_search_ddg_fallback(self, mock_fetch) -> None:
        mock_fetch.return_value = {
            "url": "https://html.duckduckgo.com/html",
            "status": 200,
            "content_type": "text/html",
            "body": SAMPLE_DDG_HTML.encode("utf-8"),
            "truncated": False,
            "redirects": 0,
        }
        cfg = WebToolsConfig(search_provider="duckduckgo", search_cache_ttl_minutes=0)
        result = run_web_search("example query", limit=2, config=cfg)
        self.assertTrue(result["success"])
        self.assertEqual(result["provider"], "duckduckgo")
        self.assertEqual(result["count"], 2)

    @patch("agent.tools.web.providers.searxng.guarded_fetch")
    def test_searxng_provider(self, mock_fetch) -> None:
        mock_fetch.return_value = {
            "url": "http://127.0.0.1:8080/search",
            "status": 200,
            "content_type": "application/json",
            "body": SAMPLE_SEARXNG_JSON,
            "truncated": False,
            "redirects": 0,
        }
        provider = SearXNGProvider()
        cfg = WebToolsConfig(searxng_base_url="http://127.0.0.1:8080")
        result = provider.search("test", limit=2, config=cfg)
        self.assertTrue(result["success"])
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["results"][0]["url"], "https://a.test")


class RegistryTests(unittest.TestCase):
    def test_web_tools_registered(self) -> None:
        from agent.tools.registry import TOOLS

        for name in ("web_search", "web_fetch", "browser"):
            self.assertIn(name, TOOLS)


SPA_SHELL_HTML = """
<html><head><title>SPA App</title></head>
<body><div id="root"></div><script>window.__NEXT_DATA__={}</script></body></html>
"""

SAMPLE_HTML = """
<html><head><title>Static</title></head><body><p>Enough readable body text here.</p></body></html>
"""


class BrowserFallbackTests(unittest.TestCase):
    def test_needs_browser_fallback_spa_shell(self) -> None:
        cfg = WebToolsConfig(
            fetch_browser_fallback=True,
            browser_enabled=True,
            fetch_min_content_chars=200,
            fetch_js_shell_detect=True,
        )
        self.assertTrue(_needs_browser_fallback(SPA_SHELL_HTML, "", cfg))
        self.assertTrue(_needs_browser_fallback(SPA_SHELL_HTML, "short", cfg))

    def test_needs_browser_fallback_static_page(self) -> None:
        cfg = WebToolsConfig(
            fetch_browser_fallback=True,
            browser_enabled=True,
            fetch_min_content_chars=200,
            fetch_js_shell_detect=True,
        )
        long_content = "x" * 250
        self.assertFalse(_needs_browser_fallback(SAMPLE_HTML, long_content, cfg))

    def test_needs_browser_fallback_disabled(self) -> None:
        cfg = WebToolsConfig(fetch_browser_fallback=False, browser_enabled=True)
        self.assertFalse(_needs_browser_fallback(SPA_SHELL_HTML, "", cfg))

    @patch("agent.tools.browser._render_page_text")
    @patch("agent.tools.web_fetch.guarded_fetch")
    def test_fetch_browser_fallback_path(self, mock_fetch, mock_render) -> None:
        mock_fetch.return_value = {
            "url": "https://spa.example/",
            "status": 200,
            "content_type": "text/html",
            "body": SPA_SHELL_HTML.encode("utf-8"),
            "truncated": False,
            "redirects": 0,
        }
        mock_render.return_value = {
            "title": "Rendered SPA",
            "url": "https://spa.example/",
            "content": "Fully rendered page content from the browser fallback path.",
            "elements": [],
        }
        with patch.dict(os.environ, {"WEB_FETCH_CACHE_TTL_MINUTES": "0"}, clear=False):
            result = fetch(None, "https://spa.example/")
        self.assertTrue(result["success"])
        self.assertEqual(result["extractor"], "browser-fallback")
        self.assertIn("rendered page content", result["content"])
        mock_render.assert_called_once()


if __name__ == "__main__":
    unittest.main()

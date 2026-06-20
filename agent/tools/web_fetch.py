"""web_fetch tool — guarded HTTP + Readability extraction."""
from __future__ import annotations

import re
import time
from typing import Any

from agent.deps import AgentDeps
from agent.tools.web.cache import TtlCache
from agent.tools.web.config import WebToolsConfig, load_web_tools_config
from agent.tools.web.extract import extract_readable_content, truncate_text
from agent.tools.web.guarded_fetch import GuardedFetchError, guarded_fetch
from agent.tools.web.ssrf import SsrFBlockedError

_FETCH_CACHE = TtlCache()

_SPA_STRONG_MARKERS = (
    "__next_data__",
    "react-root",
    "ng-app",
    "data-reactroot",
)

_EMPTY_MOUNT_PATTERNS = (
    re.compile(r'<div\s+id=["\']root["\'][^>]*>\s*</div>', re.IGNORECASE | re.DOTALL),
    re.compile(r'<div\s+id=["\']app["\'][^>]*>\s*</div>', re.IGNORECASE | re.DOTALL),
    re.compile(r'<div\s+id=["\']__next["\'][^>]*>\s*</div>', re.IGNORECASE | re.DOTALL),
)


def _needs_browser_fallback(html: str, content: str, cfg: WebToolsConfig) -> bool:
    if not cfg.fetch_browser_fallback or not cfg.browser_enabled:
        return False

    stripped = (content or "").strip()
    min_chars = cfg.fetch_min_content_chars

    if len(stripped) < min_chars:
        return True

    if not cfg.fetch_js_shell_detect:
        return False

    html_lower = html.lower()
    if any(marker in html_lower for marker in _SPA_STRONG_MARKERS):
        if len(stripped) < min_chars * 3:
            return True

    for pattern in _EMPTY_MOUNT_PATTERNS:
        if pattern.search(html):
            return True

    has_title = bool(re.search(r"<title[^>]*>\s*\S", html, re.IGNORECASE))
    return has_title and len(stripped) < min_chars


def fetch(deps: AgentDeps, url: str, extract_mode: str = "markdown") -> dict[str, Any]:
    _ = deps
    cfg = load_web_tools_config()
    if not cfg.fetch_enabled:
        return {"success": False, "error": "web_fetch is disabled"}

    target = (url or "").strip()
    if not target:
        return {"success": False, "error": "url is required"}

    cache_key = _FETCH_CACHE.make_key({"url": target, "mode": extract_mode})
    cached = _FETCH_CACHE.get(cache_key)
    if cached is not None:
        return {**cached, "cached": True}

    started = time.time()
    try:
        response = guarded_fetch(
            target,
            timeout_seconds=cfg.fetch_timeout_seconds,
            max_bytes=cfg.fetch_max_bytes,
            max_redirects=cfg.fetch_max_redirects,
            allow_private=cfg.allow_private_urls,
        )
    except SsrFBlockedError as exc:
        return {"success": False, "error": str(exc)}
    except GuardedFetchError as exc:
        return {"success": False, "error": str(exc)}

    content_type = str(response.get("content_type") or "")
    body_bytes: bytes = response["body"]
    final_url = str(response["url"])
    html = ""

    if content_type.startswith("text/markdown"):
        text = body_bytes.decode("utf-8", errors="replace")
        extracted = {"title": "", "content": text, "extractor": "markdown"}
    elif "html" in content_type or body_bytes.lstrip().startswith(b"<"):
        html = body_bytes.decode("utf-8", errors="replace")
        extracted = extract_readable_content(
            html,
            url=final_url,
            use_readability=cfg.fetch_readability,
        )
    else:
        text = body_bytes.decode("utf-8", errors="replace")
        extracted = {"title": "", "content": text, "extractor": "raw"}

    if html and _needs_browser_fallback(html, extracted.get("content") or "", cfg):
        try:
            from agent.tools.browser import _render_page_text

            rendered = _render_page_text(
                final_url,
                ephemeral=True,
                block_media=cfg.browser_block_media,
                wait_until=cfg.browser_wait_until,
                post_wait_ms=cfg.browser_post_wait_ms,
                timeout_ms=cfg.browser_timeout_seconds * 1000,
                headless=cfg.browser_headless,
                allow_private=cfg.allow_private_urls,
            )
            browser_content = (rendered.get("content") or "").strip()
            if browser_content:
                extracted = {
                    "title": rendered.get("title") or extracted.get("title") or "",
                    "content": browser_content,
                    "extractor": "browser-fallback",
                }
                final_url = str(rendered.get("url") or final_url)
        except Exception:
            pass

    content = extracted["content"]
    if extract_mode == "text":
        content = content.replace("\n", " ")
    content, truncated = truncate_text(content, cfg.fetch_max_chars)

    payload = {
        "success": True,
        "url": final_url,
        "title": extracted.get("title") or "",
        "extract_mode": extract_mode,
        "extractor": extracted.get("extractor", "unknown"),
        "content": content,
        "truncated": truncated or bool(response.get("truncated")),
        "took_ms": int((time.time() - started) * 1000),
        "external_content": {"untrusted": True, "source": "web_fetch"},
    }
    _FETCH_CACHE.set(cache_key, payload, cfg.fetch_cache_ttl_minutes * 60)
    return payload

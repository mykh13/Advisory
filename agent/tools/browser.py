"""browser tool — Playwright-based navigation (OpenClaw OSS parity, simplified)."""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any

from agent.deps import AgentDeps
from agent.tools.web.config import load_web_tools_config
from agent.tools.web.ssrf import SsrFBlockedError, validate_url

_LOCK = threading.Lock()
_SESSIONS: dict[str, "_BrowserSession"] = {}


@dataclass
class _BrowserSession:
    playwright: Any
    browser: Any
    context: Any
    page: Any
    last_url: str = ""
    created_at: float = field(default_factory=time.time)


def _require_playwright():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "Playwright is not installed. Install with: pip install playwright && playwright install chromium"
        ) from exc
    return sync_playwright


def _get_session(session_id: str, *, headless: bool) -> _BrowserSession:
    with _LOCK:
        existing = _SESSIONS.get(session_id)
        if existing is not None:
            return existing
        sync_playwright = _require_playwright()
        pw = sync_playwright().start()
        browser = pw.chromium.launch(headless=headless)
        context = browser.new_context()
        page = context.new_page()
        session = _BrowserSession(playwright=pw, browser=browser, context=context, page=page)
        _SESSIONS[session_id] = session
        return session


def _close_session(session_id: str) -> None:
    with _LOCK:
        session = _SESSIONS.pop(session_id, None)
    if session is None:
        return
    try:
        session.context.close()
        session.browser.close()
        session.playwright.stop()
    except Exception:
        pass


def _snapshot(page: Any) -> dict[str, Any]:
    data = page.evaluate(
        """() => {
            const elements = [];
            const selectors = 'a, button, input, textarea, select, [role="button"], [role="link"]';
            document.querySelectorAll(selectors).forEach((el, index) => {
                const rect = el.getBoundingClientRect();
                if (rect.width === 0 && rect.height === 0) return;
                elements.push({
                    ref: '@e' + (index + 1),
                    tag: el.tagName.toLowerCase(),
                    text: (el.innerText || el.getAttribute('aria-label') || el.getAttribute('placeholder') || '').slice(0, 160),
                    href: el.href || undefined,
                    type: el.type || undefined,
                });
            });
            return {
                title: document.title,
                url: location.href,
                text: (document.body?.innerText || '').slice(0, 8000),
                elements,
            };
        }"""
    )
    return data


def _render_page_text(
    url: str,
    *,
    ephemeral: bool = True,
    block_media: bool = True,
    wait_until: str = "networkidle",
    post_wait_ms: int = 1500,
    timeout_ms: int = 30_000,
    headless: bool = True,
    allow_private: bool = False,
) -> dict[str, Any]:
    """Render a page with Playwright and return readable text (ephemeral context by default)."""
    _ = ephemeral  # reserved — always uses a disposable browser context
    validate_url(url, allow_private=allow_private)
    sync_playwright = _require_playwright()
    pw = sync_playwright().start()
    browser = None
    context = None
    try:
        browser = pw.chromium.launch(headless=headless)
        context = browser.new_context()
        page = context.new_page()

        if block_media:
            def _route_handler(route: Any) -> None:
                if route.request.resource_type in {"image", "media", "font"}:
                    route.abort()
                else:
                    route.continue_()

            page.route("**/*", _route_handler)

        page.goto(url, wait_until=wait_until, timeout=timeout_ms)
        if wait_until == "domcontentloaded" and post_wait_ms > 0:
            page.wait_for_timeout(post_wait_ms)

        snap = _snapshot(page)
        return {
            "title": snap.get("title") or page.title(),
            "url": snap.get("url") or page.url,
            "content": snap.get("text") or "",
            "elements": snap.get("elements"),
        }
    finally:
        if context is not None:
            try:
                context.close()
            except Exception:
                pass
        if browser is not None:
            try:
                browser.close()
            except Exception:
                pass
        try:
            pw.stop()
        except Exception:
            pass


def browser(
    deps: AgentDeps,
    action: str,
    *,
    url: str | None = None,
    ref: str | None = None,
    text: str | None = None,
    session_id: str = "default",
) -> dict[str, Any]:
    _ = deps
    cfg = load_web_tools_config()
    if not cfg.browser_enabled:
        return {"success": False, "error": "browser tool is disabled"}

    action_name = (action or "").strip().lower()
    if not action_name:
        return {"success": False, "error": "action is required"}

    if action_name == "stop":
        _close_session(session_id)
        return {"success": True, "action": "stop", "session_id": session_id}

    if action_name == "status":
        with _LOCK:
            active = session_id in _SESSIONS
        return {"success": True, "action": "status", "session_id": session_id, "active": active}

    try:
        session = _get_session(session_id, headless=cfg.browser_headless)
        page = session.page
        timeout_ms = cfg.browser_timeout_seconds * 1000

        if action_name == "navigate":
            target = (url or "").strip()
            if not target:
                return {"success": False, "error": "url is required for navigate"}
            validate_url(target, allow_private=cfg.allow_private_urls)
            page.goto(target, wait_until="domcontentloaded", timeout=timeout_ms)
            session.last_url = page.url
            snap = _snapshot(page)
            text_preview = (snap.get("text") or "")[:800]
            return {
                "success": True,
                "action": "navigate",
                "url": page.url,
                "title": page.title(),
                "text_preview": text_preview,
                "elements": snap.get("elements"),
            }

        if action_name == "snapshot":
            snap = _snapshot(page)
            return {"success": True, "action": "snapshot", **snap}

        if action_name == "click":
            if not ref:
                return {"success": False, "error": "ref is required for click"}
            page.evaluate(
                """({ index }) => {
                    const selectors = 'a, button, input, textarea, select, [role="button"], [role="link"]';
                    const nodes = Array.from(document.querySelectorAll(selectors)).filter((el) => {
                        const rect = el.getBoundingClientRect();
                        return rect.width > 0 || rect.height > 0;
                    });
                    const el = nodes[index];
                    if (!el) throw new Error('Unknown ref');
                    el.click();
                }""",
                {"index": int(ref.lstrip("@e")) - 1},
            )
            page.wait_for_timeout(500)
            return {"success": True, "action": "click", "ref": ref, "url": page.url}

        if action_name == "type":
            if not ref:
                return {"success": False, "error": "ref is required for type"}
            if text is None:
                return {"success": False, "error": "text is required for type"}
            page.evaluate(
                """({ index, text }) => {
                    const selectors = 'a, button, input, textarea, select, [role="button"], [role="link"]';
                    const nodes = Array.from(document.querySelectorAll(selectors)).filter((el) => {
                        const rect = el.getBoundingClientRect();
                        return rect.width > 0 || rect.height > 0;
                    });
                    const el = nodes[index];
                    if (!el) throw new Error('Unknown ref');
                    if ('value' in el) {
                        el.value = text;
                        el.dispatchEvent(new Event('input', { bubbles: true }));
                    } else {
                        el.textContent = text;
                    }
                }""",
                {"index": int(ref.lstrip("@e")) - 1, "text": text},
            )
            return {"success": True, "action": "type", "ref": ref, "text": text}

        if action_name == "screenshot":
            png = page.screenshot(type="png", full_page=False, timeout=timeout_ms)
            return {
                "success": True,
                "action": "screenshot",
                "url": page.url,
                "bytes": len(png),
                "encoding": "base64",
                "data": __import__("base64").b64encode(png).decode("ascii"),
            }

        return {"success": False, "error": f"Unsupported browser action: {action_name}"}
    except SsrFBlockedError as exc:
        return {"success": False, "error": str(exc)}
    except Exception as exc:
        return {"success": False, "error": str(exc)}

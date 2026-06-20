"""Guarded HTTP fetch with redirect limits and byte caps."""
from __future__ import annotations

import ssl
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urljoin, urlparse

from agent.tools.web.ssrf import SsrFBlockedError, validate_url

_DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 FintechAgent/1.0"
)


class GuardedFetchError(RuntimeError):
    pass


def guarded_fetch(
    url: str,
    *,
    timeout_seconds: int = 30,
    max_bytes: int = 750_000,
    max_redirects: int = 3,
    allow_private: bool = False,
    allow_self_hosted_http: bool = False,
    headers: dict[str, str] | None = None,
    method: str = "GET",
    data: bytes | None = None,
) -> dict[str, Any]:
    current = url.strip()
    redirect_count = 0
    request_headers = {"User-Agent": _DEFAULT_USER_AGENT, **(headers or {})}

    while True:
        validate_url(
            current,
            allow_private=allow_private,
            allow_self_hosted_http=allow_self_hosted_http,
        )
        req = urllib.request.Request(current, headers=request_headers, method=method, data=data)
        opener = urllib.request.build_opener(
            urllib.request.HTTPHandler(),
            urllib.request.HTTPSHandler(context=ssl.create_default_context()),
        )
        try:
            with opener.open(req, timeout=timeout_seconds) as resp:
                final_url = resp.geturl()
                content_type = resp.headers.get_content_type()
                body = resp.read(max_bytes + 1)
                truncated = len(body) > max_bytes
                if truncated:
                    body = body[:max_bytes]
                return {
                    "url": final_url,
                    "status": resp.status,
                    "content_type": content_type,
                    "body": body,
                    "truncated": truncated,
                    "redirects": redirect_count,
                }
        except urllib.error.HTTPError as exc:
            if exc.code in {301, 302, 303, 307, 308} and redirect_count < max_redirects:
                location = exc.headers.get("Location")
                if not location:
                    raise GuardedFetchError(f"Redirect without Location header from {current}") from exc
                current = urljoin(current, location)
                redirect_count += 1
                continue
            detail = exc.read(min(max_bytes, 64_000)).decode("utf-8", errors="replace")
            raise GuardedFetchError(f"HTTP {exc.code} for {current}: {detail[:500]}") from exc
        except urllib.error.URLError as exc:
            if isinstance(getattr(exc, "reason", None), SsrFBlockedError):
                raise
            raise GuardedFetchError(f"Request failed for {current}: {exc.reason}") from exc

"""Server-side Google OAuth 2.0 (authorization-code flow) + in-memory token store.

POC scope: tokens live in a process-memory dict keyed by user id. For production,
swap ``TokenStore`` for a Postgres-backed store (Drizzle owns the table; the
backend reads/writes via asyncpg) — the method surface stays the same.

We request ``access_type=offline`` + ``prompt=consent`` so we get a refresh token
and can mint fresh access tokens without re-prompting. HTTP is stdlib ``urllib``.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Any

from backend.app.config import get_settings

AUTH_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
_EXPIRY_SKEW = 60  # refresh this many seconds before actual expiry


class OAuthError(RuntimeError):
    pass


def authorization_url(state: str) -> str:
    """Build the Google consent URL to redirect the user to."""
    s = get_settings()
    if not s.google_configured:
        raise OAuthError("Google OAuth is not configured (set GOOGLE_CLIENT_ID/SECRET).")
    params = {
        "client_id": s.google_client_id,
        "redirect_uri": s.google_redirect_uri,
        "response_type": "code",
        "scope": s.google_scopes,
        "access_type": "offline",
        "include_granted_scopes": "true",
        "prompt": "consent",
        "state": state,
    }
    return f"{AUTH_ENDPOINT}?{urllib.parse.urlencode(params)}"


def exchange_code(code: str) -> dict[str, Any]:
    """Exchange an authorization code for tokens."""
    s = get_settings()
    return _post_form(TOKEN_ENDPOINT, {
        "code": code,
        "client_id": s.google_client_id,
        "client_secret": s.google_client_secret,
        "redirect_uri": s.google_redirect_uri,
        "grant_type": "authorization_code",
    })


def _refresh(refresh_token: str) -> dict[str, Any]:
    s = get_settings()
    return _post_form(TOKEN_ENDPOINT, {
        "refresh_token": refresh_token,
        "client_id": s.google_client_id,
        "client_secret": s.google_client_secret,
        "grant_type": "refresh_token",
    })


def _post_form(url: str, data: dict[str, str]) -> dict[str, Any]:
    body = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise OAuthError(f"Google token endpoint HTTP {exc.code}: {detail[:300]}") from exc
    except urllib.error.URLError as exc:
        raise OAuthError(f"Network error reaching Google: {exc.reason}") from exc


@dataclass
class _Token:
    access_token: str
    refresh_token: str = ""
    scope: str = ""
    expiry: float = 0.0  # epoch seconds


class TokenStore:
    """In-memory token store (POC). Swap for Postgres in production."""

    def __init__(self) -> None:
        self._tokens: dict[str, _Token] = {}

    def save_from_response(self, user_id: str, resp: dict[str, Any]) -> None:
        existing = self._tokens.get(user_id)
        refresh = resp.get("refresh_token") or (existing.refresh_token if existing else "")
        self._tokens[user_id] = _Token(
            access_token=resp.get("access_token", ""),
            refresh_token=refresh,
            scope=resp.get("scope", ""),
            expiry=time.time() + float(resp.get("expires_in", 3600)),
        )

    def is_connected(self, user_id: str) -> bool:
        return user_id in self._tokens

    def scopes(self, user_id: str) -> str:
        tok = self._tokens.get(user_id)
        return tok.scope if tok else ""

    def disconnect(self, user_id: str) -> None:
        self._tokens.pop(user_id, None)

    def access_token(self, user_id: str) -> str:
        """Return a valid access token, refreshing if near expiry."""
        tok = self._tokens.get(user_id)
        if tok is None:
            raise OAuthError(f"User '{user_id}' has not connected Google Drive.")
        if time.time() >= (tok.expiry - _EXPIRY_SKEW):
            if not tok.refresh_token:
                raise OAuthError("Access token expired and no refresh token available; reconnect.")
            refreshed = _refresh(tok.refresh_token)
            self.save_from_response(user_id, {**refreshed, "refresh_token": tok.refresh_token})
            tok = self._tokens[user_id]
        return tok.access_token


# Process-wide store (POC singleton).
store = TokenStore()

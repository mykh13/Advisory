"""Backend settings, loaded from env (backend/.env, with agent/.env as fallback).

Google OAuth credentials drive the Drive integration; the Gemini key is shared
with the agent module (the document-writer reuses the same model registry path).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from agent._env import load_env

_BACKEND_ENV = Path(__file__).resolve().parents[2] / "backend" / ".env"
_AGENT_ENV = Path(__file__).resolve().parents[2] / "agent" / ".env"

# Default scope: drive.file = only files THIS app creates. Least-privilege.
DEFAULT_SCOPES = "https://www.googleapis.com/auth/drive.file"


def _load_env_files() -> None:
    load_env(_BACKEND_ENV)   # backend-specific (GOOGLE_*, FRONTEND_URL, …)
    load_env(_AGENT_ENV)     # shared fallback (GEMINI_API_KEY, …)


@dataclass(frozen=True)
class Settings:
    google_client_id: str
    google_client_secret: str
    google_redirect_uri: str
    google_scopes: str
    frontend_url: str
    gemini_api_key: str
    gemini_model: str
    default_user_id: str
    default_advisor_id: str
    default_client_id: str

    @property
    def google_configured(self) -> bool:
        return bool(self.google_client_id and self.google_client_secret)

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key)


@lru_cache
def get_settings() -> Settings:
    _load_env_files()
    return Settings(
        google_client_id=os.getenv("GOOGLE_CLIENT_ID", "").strip(),
        google_client_secret=os.getenv("GOOGLE_CLIENT_SECRET", "").strip(),
        google_redirect_uri=os.getenv(
            "GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/google/callback"
        ).strip(),
        google_scopes=os.getenv("GOOGLE_SCOPES", DEFAULT_SCOPES).strip(),
        frontend_url=os.getenv("FRONTEND_URL", "http://localhost:3000").strip().rstrip("/"),
        gemini_api_key=(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip(),
        default_user_id=os.getenv("POC_USER_ID", "demo").strip(),
        default_advisor_id=os.getenv("POC_ADVISOR_ID", "adv_001").strip(),
        default_client_id=os.getenv("POC_CLIENT_ID", "cli_001").strip(),
    )

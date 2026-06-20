"""FastAPI entrypoint for the fintech backend (POC).

Mounts the Google OAuth, documents (artifact + Drive), and chat routers. CORS is
opened to the frontend origin so the (separate) Next.js app can call it.

Run from the repo root (/home/fintech):
    .venv/bin/python -m uvicorn backend.app.main:app --reload --port 8000
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import get_settings
from backend.app.routers import chat, documents, google

settings = get_settings()

app = FastAPI(title="Fintech Advisory Backend (POC)", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(google.router)
app.include_router(documents.router)
app.include_router(chat.router)


@app.get("/health", tags=["meta"])
def health() -> dict:
    return {
        "ok": True,
        "google_configured": settings.google_configured,
        "gemini_configured": settings.gemini_configured,
        "frontend_url": settings.frontend_url,
        "redirect_uri": settings.google_redirect_uri,
    }


@app.get("/", tags=["meta"])
def root() -> dict:
    return {
        "service": "fintech-advisory-backend",
        "docs": "/docs",
        "endpoints": [
            "GET  /auth/google/login",
            "GET  /auth/google/callback",
            "GET  /auth/google/status",
            "POST /auth/google/disconnect",
            "POST /documents/generate",
            "POST /documents/save",
            "POST /chat",
        ],
    }

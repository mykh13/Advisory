"""Google OAuth routes — connect / callback / status / disconnect."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import RedirectResponse

from backend.app.config import get_settings
from backend.app.schemas.documents import DriveStatusResponse
from backend.app.services import google_oauth as oauth

router = APIRouter(prefix="/auth/google", tags=["google"])


@router.get("/login")
def login(user_id: str | None = Query(default=None)):
    """Redirect the advisor to Google's consent screen."""
    settings = get_settings()
    if not settings.google_configured:
        raise HTTPException(503, "Google OAuth not configured (set GOOGLE_CLIENT_ID/SECRET).")
    uid = user_id or settings.default_user_id
    return RedirectResponse(oauth.authorization_url(state=uid))


@router.get("/callback")
def callback(
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
):
    """OAuth redirect target: exchange the code, store tokens, bounce to frontend."""
    settings = get_settings()
    frontend = settings.frontend_url
    if error:
        return RedirectResponse(f"{frontend}/chat?drive_error={error}")
    if not code:
        raise HTTPException(400, "Missing authorization code.")
    uid = state or settings.default_user_id
    try:
        tokens = oauth.exchange_code(code)
    except oauth.OAuthError as exc:
        return RedirectResponse(f"{frontend}/chat?drive_error={exc}")
    oauth.store.save_from_response(uid, tokens)
    return RedirectResponse(f"{frontend}/chat?drive_connected=1&user_id={uid}")


@router.get("/status", response_model=DriveStatusResponse)
def status(user_id: str | None = Query(default=None)) -> DriveStatusResponse:
    settings = get_settings()
    uid = user_id or settings.default_user_id
    return DriveStatusResponse(
        connected=oauth.store.is_connected(uid),
        user_id=uid,
        scopes=oauth.store.scopes(uid),
        google_configured=settings.google_configured,
    )


@router.post("/disconnect", response_model=DriveStatusResponse)
def disconnect(user_id: str | None = Query(default=None)) -> DriveStatusResponse:
    settings = get_settings()
    uid = user_id or settings.default_user_id
    oauth.store.disconnect(uid)
    return DriveStatusResponse(connected=False, user_id=uid, google_configured=settings.google_configured)

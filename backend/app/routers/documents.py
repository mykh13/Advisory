"""Document routes — generate an artifact, and save it to Google Drive.

Flow: POST /documents/generate  -> Gemini writes a doc -> Artifact (canvas).
      POST /documents/save      -> convert to HTML -> create a Google Doc in Drive.

Saving is a deliberate, separate step (the human-in-the-loop gate): the advisor
reviews the artifact in the canvas, then chooses to persist it to their Drive.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.app.config import get_settings
from backend.app.schemas.documents import (
    GenerateDocumentRequest,
    GenerateDocumentResponse,
    SaveToDriveRequest,
    SaveToDriveResponse,
)
from backend.app.services import documents as docsvc
from backend.app.services import google_drive as drive
from backend.app.services import google_oauth as oauth
from backend.app.services.markdown_html import markdown_to_html

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/generate", response_model=GenerateDocumentResponse)
def generate(req: GenerateDocumentRequest) -> GenerateDocumentResponse:
    settings = get_settings()
    if not settings.gemini_configured:
        raise HTTPException(503, "Gemini not configured (set GEMINI_API_KEY).")

    advisor_id = req.advisor_id or settings.default_advisor_id
    context = ""
    if req.client_id:
        context = docsvc.client_context(advisor_id, req.client_id)

    try:
        artifact = docsvc.generate_document(
            settings, prompt=req.prompt, client_context=context, title_hint=req.title_hint
        )
    except Exception as exc:  # noqa: BLE001 — surface generation failures cleanly
        raise HTTPException(502, f"Document generation failed: {exc}") from exc
    return GenerateDocumentResponse(artifact=artifact)


@router.post("/save", response_model=SaveToDriveResponse)
def save(req: SaveToDriveRequest) -> SaveToDriveResponse:
    settings = get_settings()
    if not settings.google_configured:
        raise HTTPException(503, "Google OAuth not configured.")

    uid = req.user_id or settings.default_user_id
    if not oauth.store.is_connected(uid):
        raise HTTPException(401, f"Google Drive not connected for user '{uid}'. Hit /auth/google/login.")

    html_content = (
        req.content if req.format == "html"
        else markdown_to_html(req.content, title=req.title)
    )
    try:
        access_token = oauth.store.access_token(uid)
        result = drive.create_google_doc(
            access_token, title=req.title, html_content=html_content, folder_id=req.folder_id
        )
    except (oauth.OAuthError, drive.DriveError) as exc:
        raise HTTPException(502, f"Drive save failed: {exc}") from exc

    return SaveToDriveResponse(
        file_id=result.get("id", ""),
        name=result.get("name", req.title),
        web_view_link=result.get("webViewLink", ""),
        mime_type=result.get("mimeType", drive.GOOGLE_DOC_MIME),
    )

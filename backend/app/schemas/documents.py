"""API contracts for the document/artifact + Drive flow."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class Artifact(BaseModel):
    """A generated document, rendered in the chat canvas as an artifact."""

    id: str
    title: str
    format: str = "markdown"       # "markdown" | "html"
    content: str
    kind: str = "document"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class GenerateDocumentRequest(BaseModel):
    prompt: str
    client_id: str | None = None       # optional: ground the doc in client memory
    advisor_id: str | None = None
    title_hint: str | None = None


class GenerateDocumentResponse(BaseModel):
    artifact: Artifact


class SaveToDriveRequest(BaseModel):
    title: str
    content: str
    format: str = "markdown"           # "markdown" | "html"
    user_id: str | None = None         # which connected Google account
    folder_id: str | None = None


class SaveToDriveResponse(BaseModel):
    file_id: str
    name: str
    web_view_link: str
    mime_type: str


class DriveStatusResponse(BaseModel):
    connected: bool
    user_id: str
    scopes: str = ""
    google_configured: bool = True

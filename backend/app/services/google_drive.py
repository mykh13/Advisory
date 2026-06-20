"""Google Drive: create a native Google Doc from HTML.

Uses a multipart/related ``files.create`` upload with the target mimeType set to
``application/vnd.google-apps.document`` so Drive converts the uploaded HTML into
an editable Google Doc. stdlib ``urllib`` only.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

UPLOAD_ENDPOINT = (
    "https://www.googleapis.com/upload/drive/v3/files"
    "?uploadType=multipart&fields=id,name,webViewLink,mimeType"
)
GOOGLE_DOC_MIME = "application/vnd.google-apps.document"
_BOUNDARY = "----artifactboundary7f3a"


class DriveError(RuntimeError):
    pass


def create_google_doc(
    access_token: str,
    *,
    title: str,
    html_content: str,
    folder_id: str | None = None,
) -> dict[str, Any]:
    """Create a Google Doc from HTML; returns {id, name, webViewLink, mimeType}."""
    metadata: dict[str, Any] = {"name": title, "mimeType": GOOGLE_DOC_MIME}
    if folder_id:
        metadata["parents"] = [folder_id]

    body = (
        f"--{_BOUNDARY}\r\n"
        "Content-Type: application/json; charset=UTF-8\r\n\r\n"
        f"{json.dumps(metadata)}\r\n"
        f"--{_BOUNDARY}\r\n"
        "Content-Type: text/html; charset=UTF-8\r\n\r\n"
        f"{html_content}\r\n"
        f"--{_BOUNDARY}--"
    ).encode("utf-8")

    req = urllib.request.Request(
        UPLOAD_ENDPOINT, data=body, method="POST",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": f"multipart/related; boundary={_BOUNDARY}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise DriveError(f"Drive upload HTTP {exc.code}: {detail[:300]}") from exc
    except urllib.error.URLError as exc:
        raise DriveError(f"Network error reaching Drive: {exc.reason}") from exc

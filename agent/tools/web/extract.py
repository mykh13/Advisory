"""HTML extraction — Readability when available, basic cleanup otherwise."""
from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Any


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._chunks: list[str] = []
        self.title = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "noscript"}:
            self._skip_depth += 1
        if tag == "title" and self._skip_depth == 0:
            self._in_title = True
        else:
            self._in_title = getattr(self, "_in_title", False)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript"} and self._skip_depth:
            self._skip_depth -= 1
        if tag == "title":
            self._in_title = False
        if self._skip_depth == 0 and tag in {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "tr"}:
            self._chunks.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if getattr(self, "_in_title", False):
            self.title += data
            return
        text = data.strip()
        if text:
            self._chunks.append(text + " ")

    def text(self) -> str:
        return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", "".join(self._chunks))).strip()


def _readability_extract(html: str, url: str) -> dict[str, str] | None:
    try:
        from readability import Document  # type: ignore[import-untyped]
    except ImportError:
        return None
    try:
        doc = Document(html, url=url)
        summary_html = doc.summary(html_partial=True)
        parser = _TextExtractor()
        parser.feed(summary_html)
        title = doc.title() or parser.title
        text = parser.text()
        if not text:
            return None
        return {"title": title.strip(), "content": text, "extractor": "readability-lxml"}
    except Exception:
        return None


def extract_readable_content(html: str, *, url: str, use_readability: bool = True) -> dict[str, Any]:
    if use_readability:
        readability = _readability_extract(html, url)
        if readability:
            return readability

    parser = _TextExtractor()
    parser.feed(html)
    text = parser.text()
    return {
        "title": parser.title.strip(),
        "content": text,
        "extractor": "basic-html",
    }


def truncate_text(text: str, max_chars: int) -> tuple[str, bool]:
    if len(text) <= max_chars:
        return text, False
    return text[: max_chars - 3].rstrip() + "...", True

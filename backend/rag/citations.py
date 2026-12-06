from __future__ import annotations

import re
from urllib.parse import urlsplit

from pipeline.store import DocumentRecord, MatchedChunk


def source_list(answer: str, chunks: list[MatchedChunk], documents: dict[int, DocumentRecord]) -> str:
    """Build links for source numbers actually cited in the answer."""
    markers = re.findall(r"(?<![\[\\])\[([0-9]+(?:[ \t]*,[ \t]*[0-9]+)*)\](?!\()", answer)
    cited_numbers = {number.strip() for marker in markers for number in marker.split(",")}
    lines = []
    for number, chunk in enumerate(chunks, start=1):
        if str(number) not in cited_numbers:
            continue
        document = documents.get(chunk.document_id)
        if not document or not document.url:
            continue
        url = document.url
        if any(char.isspace() or char in '<>\\' for char in url):
            continue
        try:
            parsed = urlsplit(url)
        except ValueError:
            continue
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            continue
        url = url.replace("(", "%28").replace(")", "%29")
        title = _markdown_text(document.title or "Untitled source")
        details = " · ".join(_markdown_text(value) for value in (document.author, document.licence) if value)
        suffix = f" — {details}" if details else ""
        lines.append(f"- [{number}] [{title}]({url}){suffix}")
    return "\n\n**Sources**\n\n" + "\n".join(lines) if lines else ""


def _markdown_text(value: str) -> str:
    return re.sub(r"([\\\[\]<>*_`])", r"\\\1", " ".join(value.split()))

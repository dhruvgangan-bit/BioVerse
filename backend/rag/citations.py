from __future__ import annotations

from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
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
        url = _safe_url(document.url)
        if not url:
            continue
        title = _markdown_text(document.title or "Untitled source")
        details = " · ".join(_markdown_text(value) for value in (document.author, document.licence) if value)
        suffix = f" — {details}" if details else ""
        locations = _section_locations(document, chunk)
        location_suffix = f" · {'; '.join(locations)}" if locations else ""
        lines.append(f"- [{number}] [{title}]({url}){suffix}{location_suffix}")
    return "\n\n**Sources**\n\n" + "\n".join(lines) if lines else ""


def _markdown_text(value: str) -> str:
    return re.sub(r"([\\\[\]<>*_`])", r"\\\1", " ".join(value.split()))


def _safe_url(url: str) -> str | None:
    if any(char.isspace() or char in '<>\\' for char in url):
        return None
    try:
        parsed = urlsplit(url)
    except ValueError:
        return None
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return None
    return url.replace("(", "%28").replace(")", "%29")


@lru_cache(maxsize=1)
def _section_index() -> dict:
    path = Path(__file__).with_name("citation_sections.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _section_locations(document: DocumentRecord, chunk: MatchedChunk) -> list[str]:
    book = _section_index().get(document.source_id)
    if not book or document.source != "manual_markdown":
        return []
    digest = sha256(chunk.content.encode()).hexdigest()
    locations = []
    for index in book["chunks"].get(digest, []):
        section = book["sections"][index]
        title = _markdown_text(section["section"])
        url = _safe_url(section.get("url", ""))
        link = f"[{title}]({url})" if url else title
        page = section.get("section_start_page")
        locations.append(f"{link} (section starts on p. {page})" if page else link)
    return locations

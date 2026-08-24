from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

import fitz


DOI_PATTERN = re.compile(r"\b10\.\d{4,9}/[^\s]+\b", re.IGNORECASE)
PAGE_NUMBER_PATTERN = re.compile(
    r"^(?:page\s*)?\d{1,4}$|^\d{1,4}\s*\/\s*\d{1,4}$",
    re.IGNORECASE,
)
HYPHENATED_BREAK_PATTERN = re.compile(r"(\w)-\n(\w)")
MULTIPLE_NEWLINES_PATTERN = re.compile(r"\n{2,}")
WHITESPACE_PATTERN = re.compile(r"[ \t]+")


@dataclass
class ExtractedDocument:
    text: str
    page_count: int
    title: str | None = None


def _normalize_line(line: str) -> str:
    return WHITESPACE_PATTERN.sub(" ", line.strip())


def _is_noise_line(line: str) -> bool:
    normalized = _normalize_line(line)
    if not normalized:
        return True
    if len(normalized) <= 3 and PAGE_NUMBER_PATTERN.match(normalized):
        return True
    if DOI_PATTERN.search(normalized) and len(normalized) < 80:
        return True
    if normalized.lower().startswith("copyright"):
        return True
    return False


def _detect_repeated_margin_lines(page_lines: list[list[str]], margin_ratio: float = 0.12) -> set[str]:
    """Find header/footer lines repeated on most pages."""
    if not page_lines:
        return set()

    top_counts: Counter[str] = Counter()
    bottom_counts: Counter[str] = Counter()
    threshold = max(2, int(len(page_lines) * 0.6))

    for lines in page_lines:
        if not lines:
            continue
        top_limit = max(1, int(len(lines) * margin_ratio))
        bottom_limit = max(1, int(len(lines) * margin_ratio))

        for line in lines[:top_limit]:
            normalized = _normalize_line(line)
            if normalized and len(normalized) < 120:
                top_counts[normalized] += 1

        for line in lines[-bottom_limit:]:
            normalized = _normalize_line(line)
            if normalized and len(normalized) < 120:
                bottom_counts[normalized] += 1

    repeated: set[str] = set()
    for counter in (top_counts, bottom_counts):
        for line, count in counter.items():
            if count >= threshold:
                repeated.add(line)
    return repeated


def _clean_page_text(raw_text: str, repeated_lines: set[str]) -> str:
    lines = raw_text.splitlines()
    kept: list[str] = []

    for line in lines:
        normalized = _normalize_line(line)
        if not normalized:
            kept.append("")
            continue
        if normalized in repeated_lines:
            continue
        if _is_noise_line(normalized):
            continue
        kept.append(normalized)

    text = "\n".join(kept)
    text = HYPHENATED_BREAK_PATTERN.sub(r"\1\2", text)
    text = MULTIPLE_NEWLINES_PATTERN.sub("\n\n", text)
    paragraphs = [WHITESPACE_PATTERN.sub(" ", p.strip()) for p in text.split("\n\n")]
    paragraphs = [p for p in paragraphs if p]
    return "\n\n".join(paragraphs)


def extract_text_from_pdf(pdf_bytes: bytes) -> ExtractedDocument:
    """Extract and clean text from a PDF using PyMuPDF."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page_lines: list[list[str]] = []
    raw_pages: list[str] = []

    for page in doc:
        raw = page.get_text("text")
        raw_pages.append(raw)
        page_lines.append(raw.splitlines())

    repeated_lines = _detect_repeated_margin_lines(page_lines)
    cleaned_pages = [_clean_page_text(page, repeated_lines) for page in raw_pages]
    full_text = "\n\n".join(page for page in cleaned_pages if page.strip())

    title: str | None = None
    metadata = doc.metadata or {}
    if metadata.get("title"):
        title = metadata["title"].strip() or None

    page_count = doc.page_count
    doc.close()
    return ExtractedDocument(text=full_text, page_count=page_count, title=title)

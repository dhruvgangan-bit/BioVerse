"""Build the citation index from the original Markdown and publisher URLs."""

from __future__ import annotations

import argparse
from bisect import bisect_right
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from pipeline.chunker import chunk_text


BOOKS = {
    "kimball": (
        "biology-kimball-libretexts",
        re.compile(r"^#\s+((?:Unit\s+\d+|\d+(?:\.\d+)+[A-Z]?)\s*:)\s+(.+)$"),
    ),
    "botany": (
        "intro-botany-shipunov-2021",
        re.compile(r"^##\s+(\d+\.\d+)\s+(.+)$"),
    ),
}
TOC_ENTRY = re.compile(r"^(\d+\.\d+) (.+?)\s+(?:\.\s*){3,}(\d+)$", re.MULTILINE)
BOOK_BOUNDARY = re.compile(r"^# (?:Chapter \d+|INDEX|GLOSSARY|DETAILED LICENSING)\s*$", re.IGNORECASE)


def title_key(title: str) -> str:
    return re.sub(r"[\W_]+", "", unquote(title).casefold())


def section_urls(urls: list[str]) -> dict[str, str]:
    by_title: dict[str, set[str]] = {}
    for url in urls:
        path = unquote(urlsplit(url).path)
        slug = path.rstrip("/").rsplit("/", 1)[-1]
        number, separator, title = slug.partition(":")
        if separator and re.fullmatch(r"\d+(?:\.\d+)*[A-Z]?", number):
            by_title.setdefault(title_key(title), set()).add(url)
    return {title: next(iter(matches)) for title, matches in by_title.items() if len(matches) == 1}


def build_book(book: str, text: str, urls: list[str]) -> dict:
    _, heading = BOOKS[book]
    pages = {(number, title_key(title)): int(page) for number, title, page in TOC_ENTRY.findall(text)}
    links = section_urls(urls)
    sections: list[dict] = []
    # Record section offsets in the same whitespace-split words as the importer.
    starts = [0]
    active_sections: list[int | None] = [None]
    offset = 0
    for line in text.splitlines():
        match = heading.fullmatch(line.strip())
        if match:
            number, title = match.groups()
            location = {"section": f"{number} {title}"}
            if link := links.get(title_key(title)):
                location["url"] = link
            if book == "botany" and (page := pages.get((number, title_key(title)))):
                location["section_start_page"] = page
            starts.append(offset)
            active_sections.append(len(sections))
            sections.append(location)
        elif BOOK_BOUNDARY.fullmatch(line.strip()):
            starts.append(offset)
            active_sections.append(None)
        offset += len(line.split())

    locations: dict[str, list[int]] = {}
    ambiguous: set[str] = set()
    offset = 0
    overlap_words = 50
    for chunk in chunk_text(text, overlap_words=overlap_words):
        first = bisect_right(starts, offset) - 1
        last = bisect_right(starts, offset + chunk.word_count - 1)
        indexes = [item for item in active_sections[first:last] if item is not None]
        digest = sha256(chunk.content.encode()).hexdigest()
        if digest in locations and locations[digest] != indexes:
            ambiguous.add(digest)
        locations[digest] = indexes
        offset += chunk.word_count - overlap_words

    return {
        "sections": sections,
        "chunks": {digest: indexes for digest, indexes in locations.items() if indexes and digest not in ambiguous},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kimball", type=Path, required=True)
    parser.add_argument("--botany", type=Path, required=True)
    parser.add_argument("--links", type=Path, required=True, help="JSON mapping book keys to publisher URL lists")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    links = json.loads(args.links.read_text(encoding="utf-8"))
    books = {}
    for book, (source_id, _) in BOOKS.items():
        index = build_book(book, getattr(args, book).read_text(encoding="utf-8"), links[book])
        books[source_id] = index
        linked_sections = sum("url" in section for section in index["sections"])
        print(f"{book}: {len(index['chunks'])} chunks matched to headings, {linked_sections} section links")
    args.output.write_text(json.dumps(books, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

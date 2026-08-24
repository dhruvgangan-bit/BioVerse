from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TextChunk:
    content: str
    chunk_index: int
    word_count: int


def _word_split(text: str) -> list[str]:
    return [word for word in text.split() if word]


def chunk_text(
    text: str,
    chunk_size_words: int = 500,
    overlap_words: int = 50,
) -> list[TextChunk]:
    """Split text into fixed-size word chunks with optional overlap."""
    words = _word_split(text)
    if not words:
        return []

    if overlap_words >= chunk_size_words:
        overlap_words = max(0, chunk_size_words // 10)

    chunks: list[TextChunk] = []
    start = 0
    chunk_index = 0

    while start < len(words):
        end = min(start + chunk_size_words, len(words))
        chunk_words = words[start:end]
        content = " ".join(chunk_words)
        chunks.append(
            TextChunk(
                content=content,
                chunk_index=chunk_index,
                word_count=len(chunk_words),
            )
        )
        chunk_index += 1
        if end >= len(words):
            break
        start = end - overlap_words

    return chunks

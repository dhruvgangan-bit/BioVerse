"""Import one openly licensed Markdown source into Supabase pgvector."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Allow direct execution from the backend/scripts folder.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import get_settings
from pipeline.chunker import chunk_text
from pipeline.embedder import GeminiEmbedder
from pipeline.store import VectorStore


def is_non_commercial_licence(licence: str) -> bool:
    normalised = licence.upper().replace("_", "-")
    return "CC BY-NC" in normalised or "NON-COMMERCIAL" in normalised


def import_markdown(
    *,
    file_path: Path,
    title: str,
    author: str,
    source_url: str,
    licence: str,
    source_id: str,
) -> tuple[int, int]:
    if is_non_commercial_licence(licence):
        raise ValueError("Non-commercial licensed sources cannot be imported")

    text = file_path.read_text(encoding="utf-8")
    chunks = chunk_text(text)
    if not chunks:
        raise ValueError("The Markdown file contains no importable text")

    settings = get_settings()
    store = VectorStore(settings)
    if store.document_exists("manual_markdown", source_id):
        raise ValueError("This source is already in Supabase")

    print(f"Creating embeddings for {len(chunks)} chunks...", flush=True)
    embeddings = GeminiEmbedder(settings).embed_batch(
        [chunk.content for chunk in chunks],
        batch_size=20,
    )
    print("Writing source metadata to Supabase...", flush=True)
    document = store.insert_document(
        title=title,
        source="manual_markdown",
        source_id=source_id,
        url=source_url,
        author=author,
        licence=licence,
    )
    try:
        print("Writing embedded chunks to Supabase...", flush=True)
        inserted = store.insert_chunks(
            document.id,
            [
                {
                    "chunk_index": chunk.chunk_index,
                    "content": chunk.content,
                    "word_count": chunk.word_count,
                    "embedding": embedding,
                }
                for chunk, embedding in zip(chunks, embeddings, strict=True)
            ],
        )
    except Exception:
        store.delete_document(document.id)
        raise

    return document.id, inserted


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Import one Markdown biology source")
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--author", required=True)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--licence", required=True)
    parser.add_argument("--source-id", required=True)
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    document_id, chunk_count = import_markdown(
        file_path=args.file,
        title=args.title,
        author=args.author,
        source_url=args.source_url,
        licence=args.licence,
        source_id=args.source_id,
    )
    print(f"Imported document {document_id} with {chunk_count} chunks")

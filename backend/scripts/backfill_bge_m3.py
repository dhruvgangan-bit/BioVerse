"""Index existing Supabase chunks with BGE-M3, skipping completed rows."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import get_settings
from pipeline.embedder import CloudflareEmbedder
from pipeline.store import VectorStore


def backfill(limit: int | None, document_id: int | None = None) -> int:
    settings = get_settings()
    embedder = CloudflareEmbedder(settings)
    table = VectorStore(settings).client.table("chunks")
    completed = 0

    while limit is None or completed < limit:
        batch_size = 16 if limit is None else min(16, limit - completed)
        query = table.select("id,content").is_("embedding_bge_m3", "null")
        if document_id is not None:
            query = query.eq("document_id", document_id)
        rows = query.order("id").limit(batch_size).execute().data
        if not rows:
            break
        vectors = embedder.embed_batch([row["content"] for row in rows])
        for row, vector in zip(rows, vectors, strict=True):
            table.update({"embedding_bge_m3": vector}).eq("id", row["id"]).is_(
                "embedding_bge_m3", "null"
            ).execute()
        completed += len(rows)
        print(f"Processed {completed} chunks this run", flush=True)

    return completed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="Maximum chunks to process for a pilot run")
    parser.add_argument("--document-id", type=int, help="Restrict the pilot to one known source")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    print(f"Finished processing {backfill(args.limit, args.document_id)} chunks this run")

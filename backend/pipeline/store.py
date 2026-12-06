from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from supabase import Client, create_client

from config import Settings, get_settings


@dataclass
class DocumentRecord:
    id: int
    title: str | None
    source: str
    source_id: str | None
    url: str
    author: str | None = None
    licence: str | None = None


@dataclass
class MatchedChunk:
    id: str
    document_id: int
    content: str
    similarity: float


class VectorStore:
    """Supabase pgvector storage for retrieved biology sources."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        if not self.settings.supabase_url or not self.settings.supabase_service_key:
            raise ValueError("SUPABASE_URL and SUPABASE_SERVICE_KEY are required")
        self.client: Client = create_client(
            self.settings.supabase_url,
            self.settings.supabase_service_key,
        )

    @staticmethod
    def _document_from_row(row: dict[str, Any]) -> DocumentRecord:
        return DocumentRecord(
            id=int(row["id"]),
            title=row.get("title"),
            source=row["source"],
            source_id=row.get("source_id"),
            url=row["url"],
            author=row.get("author"),
            licence=row.get("licence"),
        )

    def document_exists(self, source: str, source_id: str | None) -> bool:
        if not source_id:
            return False
        response = (
            self.client.table("documents")
            .select("id")
            .eq("source", source)
            .eq("source_id", source_id)
            .limit(1)
            .execute()
        )
        return bool(response.data)

    def insert_document(
        self,
        *,
        title: str | None,
        source: str,
        source_id: str | None,
        url: str,
        author: str | None = None,
        licence: str | None = None,
    ) -> DocumentRecord:
        response = (
            self.client.table("documents")
            .insert(
                {
                    "title": title,
                    "source": source,
                    "source_id": source_id,
                    "url": url,
                    "author": author,
                    "licence": licence,
                }
            )
            .execute()
        )
        if not response.data:
            raise RuntimeError("Supabase did not return the inserted document")
        return self._document_from_row(response.data[0])

    def insert_chunks(
        self,
        document_id: int,
        chunks: list[dict[str, Any]],
    ) -> int:
        if not chunks:
            return 0

        column = "embedding_bge_m3" if self.settings.embedding_provider == "cloudflare" else "embedding"
        rows = [
            {
                "document_id": document_id,
                "chunk_index": chunk["chunk_index"],
                "content": chunk["content"],
                "word_count": chunk["word_count"],
                column: chunk["embedding"],
            }
            for chunk in chunks
        ]
        response = self.client.table("chunks").insert(rows).execute()
        return len(response.data or rows)

    def delete_document(self, document_id: int) -> None:
        self.client.table("documents").delete().eq("id", document_id).execute()

    def search_similar_chunks(
        self,
        query_embedding: list[float],
        *,
        top_k: int | None = None,
        threshold: float | None = None,
    ) -> list[MatchedChunk]:
        use_bge = self.settings.embedding_provider == "cloudflare"
        default_threshold = (
            self.settings.bge_m3_similarity_threshold if use_bge else self.settings.rag_similarity_threshold
        )
        response = self.client.rpc(
            "match_chunks_bge_m3" if use_bge else "match_chunks",
            {
                "query_embedding": query_embedding,
                "match_count": top_k or self.settings.rag_top_k,
                "match_threshold": (
                    threshold
                    if threshold is not None
                    else default_threshold
                ),
            },
        ).execute()
        return [
            MatchedChunk(
                id=str(row["id"]),
                document_id=int(row["document_id"]),
                content=row["content"],
                similarity=float(row["similarity"]),
            )
            for row in (response.data or [])
        ]

    def get_documents_by_ids(self, document_ids: list[int]) -> dict[int, DocumentRecord]:
        if not document_ids:
            return {}
        response = (
            self.client.table("documents")
            .select("id,title,source,source_id,url,author,licence")
            .in_("id", document_ids)
            .execute()
        )
        records = [self._document_from_row(row) for row in (response.data or [])]
        return {record.id: record for record in records}

    def list_documents(self) -> list[dict[str, Any]]:
        documents_response = (
            self.client.table("documents")
            .select("id,title,source,source_id,url,author,licence,scraped_at")
            .order("scraped_at", desc=True)
            .execute()
        )
        chunks_response = self.client.table("chunks").select("document_id,word_count").execute()
        chunk_stats: dict[int, dict[str, int]] = {}
        for chunk in chunks_response.data or []:
            document_id = int(chunk["document_id"])
            stats = chunk_stats.setdefault(document_id, {"count": 0, "words": 0})
            stats["count"] += 1
            stats["words"] += int(chunk["word_count"])

        return [
            {
                **row,
                "chunk_count": chunk_stats.get(int(row["id"]), {}).get("count", 0),
                "total_words": chunk_stats.get(int(row["id"]), {}).get("words", 0),
            }
            for row in (documents_response.data or [])
        ]

    def get_document_chunks(self, document_id: int) -> list[dict[str, Any]]:
        response = (
            self.client.table("chunks")
            .select("id,chunk_index,content,word_count,created_at")
            .eq("document_id", document_id)
            .order("chunk_index")
            .execute()
        )
        return response.data or []

    def clear_all_documents(self) -> dict[str, int]:
        stats = self.get_stats()
        self.client.table("documents").delete().gte("id", 0).execute()
        return {"deleted_documents": stats["documents"], "deleted_chunks": stats["chunks"]}

    def get_stats(self) -> dict[str, int]:
        documents_response = self.client.table("documents").select("id", count="exact").execute()
        chunks_response = self.client.table("chunks").select("word_count", count="exact").execute()
        return {
            "documents": documents_response.count or 0,
            "chunks": chunks_response.count or 0,
            "total_words": sum(int(row["word_count"]) for row in (chunks_response.data or [])),
        }

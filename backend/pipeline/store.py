from __future__ import annotations

import json
import os
import sqlite3
import threading
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from config import Settings, get_settings


@dataclass
class DocumentRecord:
    id: int
    title: str | None
    source: str
    source_id: str | None
    url: str


@dataclass
class MatchedChunk:
    id: str
    document_id: int
    content: str
    similarity: float


class VectorStore:
    """Local, zero-setup persistent vector store powered by SQLite and NumPy."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        db_path = Path(self.settings.database_path)
        if not db_path.is_absolute():
            # Resolve relative to backend folder
            backend_dir = Path(__file__).resolve().parent.parent
            db_path = backend_dir / db_path
        
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path = str(db_path)
        self._lock = threading.Lock()
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_db(self) -> None:
        with self._lock, self._get_connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT,
                    source TEXT NOT NULL,
                    source_id TEXT,
                    url TEXT NOT NULL,
                    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(source, source_id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chunks (
                    id TEXT PRIMARY KEY,
                    document_id INTEGER NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    word_count INTEGER NOT NULL,
                    embedding BLOB NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_chunks_doc_id ON chunks(document_id)"
            )
            conn.commit()

    def document_exists(self, source: str, source_id: str | None) -> bool:
        if not source_id:
            return False
        with self._lock, self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT 1 FROM documents WHERE source = ? AND source_id = ? LIMIT 1",
                (source, source_id),
            )
            return cursor.fetchone() is not None

    def insert_document(
        self,
        *,
        title: str | None,
        source: str,
        source_id: str | None,
        url: str,
    ) -> DocumentRecord:
        with self._lock, self._get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO documents (title, source, source_id, url)
                VALUES (?, ?, ?, ?)
                """,
                (title, source, source_id, url),
            )
            conn.commit()
            doc_id = cursor.lastrowid
            if doc_id is None:
                raise RuntimeError("Failed to insert document into local database")
            return DocumentRecord(
                id=doc_id,
                title=title,
                source=source,
                source_id=source_id,
                url=url,
            )

    def insert_chunks(
        self,
        document_id: int,
        chunks: list[dict[str, Any]],
    ) -> int:
        if not chunks:
            return 0

        rows = []
        for chunk in chunks:
            chunk_id = chunk.get("id") or str(uuid.uuid4())
            emb = chunk["embedding"]
            emb_bytes = np.array(emb, dtype=np.float32).tobytes()
            rows.append(
                (
                    chunk_id,
                    document_id,
                    chunk["chunk_index"],
                    chunk["content"],
                    chunk["word_count"],
                    emb_bytes,
                )
            )

        with self._lock, self._get_connection() as conn:
            conn.executemany(
                """
                INSERT INTO chunks (id, document_id, chunk_index, content, word_count, embedding)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
            conn.commit()
            return len(rows)

    def delete_document(self, document_id: int) -> None:
        """Delete a document and cascade-delete any associated chunks."""
        with self._lock, self._get_connection() as conn:
            conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))
            conn.commit()

    def search_similar_chunks(
        self,
        query_embedding: list[float],
        *,
        top_k: int | None = None,
        threshold: float | None = None,
    ) -> list[MatchedChunk]:
        top_k = top_k or self.settings.rag_top_k
        threshold = threshold if threshold is not None else self.settings.rag_similarity_threshold

        with self._lock, self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT id, document_id, content, embedding FROM chunks"
            )
            rows = cursor.fetchall()

        if not rows:
            return []

        chunk_ids: list[str] = []
        doc_ids: list[int] = []
        contents: list[str] = []
        vectors: list[np.ndarray] = []

        for row in rows:
            chunk_ids.append(row["id"])
            doc_ids.append(row["document_id"])
            contents.append(row["content"])
            vec = np.frombuffer(row["embedding"], dtype=np.float32)
            vectors.append(vec)

        matrix = np.stack(vectors)  # shape (N, D)
        query_vec = np.array(query_embedding, dtype=np.float32)  # shape (D,)

        query_norm = np.linalg.norm(query_vec)
        if query_norm == 0:
            return []

        matrix_norms = np.linalg.norm(matrix, axis=1)
        matrix_norms[matrix_norms == 0] = 1e-10

        similarities = np.dot(matrix, query_vec) / (matrix_norms * query_norm)

        indices = np.where(similarities >= threshold)[0]
        if len(indices) == 0:
            return []

        sorted_filtered = indices[np.argsort(-similarities[indices])][:top_k]

        matches: list[MatchedChunk] = []
        for idx in sorted_filtered:
            matches.append(
                MatchedChunk(
                    id=chunk_ids[idx],
                    document_id=doc_ids[idx],
                    content=contents[idx],
                    similarity=float(similarities[idx]),
                )
            )
        return matches

    def get_documents_by_ids(self, document_ids: list[int]) -> dict[int, DocumentRecord]:
        if not document_ids:
            return {}

        placeholders = ",".join("?" for _ in document_ids)
        with self._lock, self._get_connection() as conn:
            cursor = conn.execute(
                f"SELECT id, title, source, source_id, url FROM documents WHERE id IN ({placeholders})",
                document_ids,
            )
            rows = cursor.fetchall()

        return {
            row["id"]: DocumentRecord(
                id=row["id"],
                title=row["title"],
                source=row["source"],
                source_id=row["source_id"],
                url=row["url"],
            )
            for row in rows
        }

    def list_documents(self) -> list[dict[str, Any]]:
        with self._lock, self._get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT 
                    d.id, 
                    d.title, 
                    d.source, 
                    d.source_id, 
                    d.url, 
                    d.scraped_at,
                    COUNT(c.id) AS chunk_count,
                    COALESCE(SUM(c.word_count), 0) AS total_words
                FROM documents d
                LEFT JOIN chunks c ON d.id = c.document_id
                GROUP BY d.id
                ORDER BY d.scraped_at DESC
                """
            )
            rows = cursor.fetchall()
            return [
                {
                    "id": row["id"],
                    "title": row["title"],
                    "source": row["source"],
                    "source_id": row["source_id"],
                    "url": row["url"],
                    "scraped_at": row["scraped_at"],
                    "chunk_count": row["chunk_count"],
                    "total_words": row["total_words"],
                }
                for row in rows
            ]

    def get_document_chunks(self, document_id: int) -> list[dict[str, Any]]:
        with self._lock, self._get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT id, chunk_index, content, word_count, created_at
                FROM chunks
                WHERE document_id = ?
                ORDER BY chunk_index ASC
                """,
                (document_id,),
            )
            rows = cursor.fetchall()
            return [
                {
                    "id": row["id"],
                    "chunk_index": row["chunk_index"],
                    "content": row["content"],
                    "word_count": row["word_count"],
                    "created_at": row["created_at"],
                }
                for row in rows
            ]

    def clear_all_documents(self) -> dict[str, int]:
        """Wipe all documents and chunks from the local database."""
        with self._lock, self._get_connection() as conn:
            doc_count = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            chunk_count = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            conn.execute("DELETE FROM chunks")
            conn.execute("DELETE FROM documents")
            conn.commit()
            return {"deleted_documents": doc_count, "deleted_chunks": chunk_count}

    def get_stats(self) -> dict[str, int]:
        with self._lock, self._get_connection() as conn:
            doc_count = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            chunk_count = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            total_words = conn.execute("SELECT COALESCE(SUM(word_count), 0) FROM chunks").fetchone()[0]
            return {"documents": doc_count, "chunks": chunk_count, "total_words": total_words}

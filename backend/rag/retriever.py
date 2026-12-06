from __future__ import annotations

from dataclasses import dataclass

from pipeline.embedder import get_embedder
from pipeline.store import DocumentRecord, MatchedChunk, VectorStore
from config import Settings, get_settings


@dataclass
class RetrievedContext:
    chunks: list[MatchedChunk]
    document_titles: dict[int, str | None]
    documents: dict[int, DocumentRecord]


class ContextRetriever:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.store = VectorStore(self.settings)
        self.embedder = get_embedder(self.settings)

    def retrieve(self, question: str) -> RetrievedContext:
        query_embedding = self.embedder.embed_query(question)
        matches = self.store.search_similar_chunks(query_embedding)
        document_ids = list({match.document_id for match in matches})
        documents = self.store.get_documents_by_ids(document_ids)
        titles = {doc_id: record.title for doc_id, record in documents.items()}
        return RetrievedContext(chunks=matches, document_titles=titles, documents=documents)

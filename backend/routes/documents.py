from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from config import get_settings
from pipeline.store import VectorStore

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.get("")
def list_documents() -> dict[str, Any]:
    settings = get_settings()
    store = VectorStore(settings)
    docs = store.list_documents()
    stats = store.get_stats()
    return {"documents": docs, "stats": stats}


@router.get("/{document_id}/chunks")
def get_document_chunks(document_id: int) -> dict[str, Any]:
    settings = get_settings()
    store = VectorStore(settings)
    chunks = store.get_document_chunks(document_id)
    return {"document_id": document_id, "chunks": chunks}


@router.delete("/{document_id}")
def delete_document(document_id: int) -> dict[str, Any]:
    settings = get_settings()
    store = VectorStore(settings)
    store.delete_document(document_id)
    return {"success": True, "deleted_id": document_id}


@router.delete("")
def clear_all_documents() -> dict[str, Any]:
    settings = get_settings()
    store = VectorStore(settings)
    result = store.clear_all_documents()
    return {"success": True, **result}

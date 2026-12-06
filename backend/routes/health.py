from __future__ import annotations

from fastapi import APIRouter

from config import get_settings
from pipeline.store import VectorStore

router = APIRouter()


@router.get("/health")
def health_check() -> dict:
    settings = get_settings()
    stats = {"documents": 0, "chunks": 0}
    db_ok = False
    try:
        store = VectorStore(settings)
        stats = store.get_stats()
        db_ok = True
    except Exception:
        pass

    return {
        "status": "ok",
        "llm_provider": settings.llm_provider,
        "embedding_provider": settings.embedding_provider,
        "database_type": "supabase_pgvector",
        "database_ready": db_ok,
        "document_count": stats["documents"],
        "chunk_count": stats["chunks"],
        "gemini_configured": bool(settings.gemini_api_key),
        "groq_configured": bool(settings.groq_api_key),
    }

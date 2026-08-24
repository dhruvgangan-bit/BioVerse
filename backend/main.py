from __future__ import annotations

try:
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from routes.chat import router as chat_router
from routes.documents import router as documents_router
from routes.health import router as health_router
from routes.scrape import router as scrape_router

app = FastAPI(
    title="BioVerse RAG Backend",
    description="Biomedical PDF ingestion, vector search, and streaming Q&A",
    version="0.1.0",
)

settings = get_settings()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)

app.include_router(health_router)
app.include_router(scrape_router)
app.include_router(chat_router)
app.include_router(documents_router)


@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), geolocation=(), microphone=()"
    return response


@app.get("/")
def root() -> dict:
    return {
        "service": "BioGPT RAG Backend",
        "endpoints": {
            "health": "/health",
            "scrape": "POST /api/scrape",
            "chat": "POST /api/chat",
        },
    }

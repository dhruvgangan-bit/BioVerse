from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, Field

from fastapi import APIRouter, HTTPException, Request

from config import get_settings
from pipeline.scraper import ScraperOrchestrator
from security.rate_limit import SlidingWindowRateLimiter, enforce_rate_limit

router = APIRouter(prefix="/api", tags=["scrape"])
settings = get_settings()
scrape_rate_limiter = SlidingWindowRateLimiter(
    settings.scrape_rate_limit_per_10_minutes,
    window_seconds=600,
)


class ScrapeRequest(BaseModel):
    query: str | None = Field(default=None, min_length=3, max_length=500, description="Topic keywords for arXiv and PMC search")
    urls: list[Annotated[str, Field(min_length=1, max_length=2048)]] = Field(
        default_factory=list,
        max_length=10,
        description="Manual PDF URLs to ingest",
    )
    max_papers: int | None = Field(default=None, ge=1, le=10)


class ScrapeDocumentResponse(BaseModel):
    id: str
    title: str | None
    source: str
    source_id: str | None
    url: str
    chunks: int
    status: str


class ScrapeResponse(BaseModel):
    scraped: int
    skipped: int
    failed: int
    documents: list[ScrapeDocumentResponse]
    errors: list[str]


@router.post("/scrape", response_model=ScrapeResponse)
async def scrape_documents(payload: ScrapeRequest, request: Request) -> ScrapeResponse:
    await enforce_rate_limit(request, scrape_rate_limiter)
    if not payload.query and not payload.urls:
        raise HTTPException(
            status_code=400,
            detail="Provide a topic query and/or at least one PDF URL to scrape.",
        )

    settings = get_settings()
    if not settings.gemini_api_key:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY is required for embeddings")

    orchestrator = ScraperOrchestrator(settings)
    result = await orchestrator.run(
        query=payload.query,
        urls=payload.urls,
        max_papers=payload.max_papers,
    )

    return ScrapeResponse(
        scraped=result.scraped,
        skipped=result.skipped,
        failed=result.failed,
        documents=[
            ScrapeDocumentResponse(
                id=str(doc.id),
                title=doc.title,
                source=doc.source,
                source_id=doc.source_id,
                url=doc.url,
                chunks=doc.chunks,
                status=doc.status,
            )
            for doc in result.documents
        ],
        errors=result.errors,
    )

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field

from config import Settings, get_settings
from pipeline.chunker import chunk_text
from pipeline.embedder import GeminiEmbedder
from pipeline.extractor import extract_text_from_pdf
from pipeline.sources.arxiv import ArxivSource, PDFSourceResult
from pipeline.sources.manual import ManualURLSource
from pipeline.sources.pmc import PMCSource
from pipeline.store import DocumentRecord, VectorStore

logger = logging.getLogger(__name__)


@dataclass
class ScrapeDocumentResult:
    id: int | str
    title: str | None
    source: str
    source_id: str | None
    url: str
    chunks: int
    status: str


@dataclass
class ScrapeRunResult:
    scraped: int = 0
    skipped: int = 0
    failed: int = 0
    documents: list[ScrapeDocumentResult] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


class ScraperOrchestrator:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.store = VectorStore(self.settings)
        self.embedder = GeminiEmbedder(self.settings)
        self.arxiv = ArxivSource(self.settings)
        self.pmc = PMCSource(self.settings)
        self.manual = ManualURLSource(self.settings)

    async def run(
        self,
        *,
        query: str | None = None,
        urls: list[str] | None = None,
        max_papers: int | None = None,
    ) -> ScrapeRunResult:
        max_papers = max_papers or self.settings.scrape_max_papers
        candidates = await self._discover_sources(query=query, urls=urls, max_papers=max_papers)

        result = ScrapeRunResult()
        for candidate in candidates:
            if result.scraped >= max_papers:
                break

            if self.store.document_exists(candidate.source, candidate.source_id):
                result.skipped += 1
                result.documents.append(
                    ScrapeDocumentResult(
                        id="",
                        title=candidate.title,
                        source=candidate.source,
                        source_id=candidate.source_id,
                        url=candidate.url,
                        chunks=0,
                        status="skipped",
                    )
                )
                continue

            try:
                doc_result = await self._ingest_candidate(candidate)
                result.scraped += 1
                result.documents.append(doc_result)
                await asyncio.sleep(0.5)
            except Exception as exc:  # noqa: BLE001 - collect per-document failures
                logger.exception("Failed to ingest %s", candidate.url)
                result.failed += 1
                result.errors.append(f"{candidate.url}: {exc}")

        return result

    async def _discover_sources(
        self,
        *,
        query: str | None,
        urls: list[str] | None,
        max_papers: int,
    ) -> list[PDFSourceResult]:
        discovered: list[PDFSourceResult] = []
        seen: set[tuple[str, str]] = set()

        if urls:
            for url in urls:
                item = self.manual.build_result(url.strip())
                key = (item.source, item.source_id)
                if key not in seen:
                    seen.add(key)
                    discovered.append(item)

        if query and query.strip():
            fetch_count = max(3, max_papers)
            arxiv_results, pmc_results = await asyncio.gather(
                self.arxiv.search(query.strip(), max_results=fetch_count),
                self.pmc.search(query.strip(), max_results=fetch_count),
            )
            # Interleave sources for a balanced candidate list
            for a, p in zip(arxiv_results, pmc_results):
                for item in (a, p):
                    key = (item.source, item.source_id)
                    if key not in seen:
                        seen.add(key)
                        discovered.append(item)
            # Append any remaining
            for item in (arxiv_results[len(pmc_results):] + pmc_results[len(arxiv_results):]):
                key = (item.source, item.source_id)
                if key not in seen:
                    seen.add(key)
                    discovered.append(item)

        return discovered

    async def _ingest_candidate(self, candidate: PDFSourceResult) -> ScrapeDocumentResult:
        pdf_bytes = await self._download_pdf(candidate)
        extracted = extract_text_from_pdf(pdf_bytes)
        if not extracted.text.strip():
            raise ValueError("No extractable text found in PDF")

        title = candidate.title or extracted.title
        chunks = chunk_text(
            extracted.text,
            chunk_size_words=self.settings.chunk_size_words,
            overlap_words=self.settings.chunk_overlap_words,
        )
        if not chunks:
            raise ValueError("Chunking produced no content")

        embeddings = await asyncio.to_thread(
            self.embedder.embed_batch,
            [chunk.content for chunk in chunks],
        )

        document: DocumentRecord | None = None
        try:
            document = self.store.insert_document(
                title=title,
                source=candidate.source,
                source_id=candidate.source_id,
                url=candidate.url,
            )
            chunk_rows = [
                {
                    "document_id": document.id,
                    "chunk_index": chunk.chunk_index,
                    "content": chunk.content,
                    "word_count": chunk.word_count,
                    "embedding": embedding,
                }
                for chunk, embedding in zip(chunks, embeddings, strict=True)
            ]
            inserted = self.store.insert_chunks(document.id, chunk_rows)
        except Exception:
            if document is not None:
                try:
                    self.store.delete_document(document.id)
                except Exception:  # noqa: BLE001 - preserve the original ingestion failure
                    logger.exception("Failed to clean up partial ingestion for document %s", document.id)
            raise

        return ScrapeDocumentResult(
            id=document.id,
            title=document.title,
            source=document.source,
            source_id=document.source_id,
            url=document.url,
            chunks=inserted,
            status="scraped",
        )

    async def _download_pdf(self, candidate: PDFSourceResult) -> bytes:
        if candidate.source == "arxiv":
            return await self.arxiv.download_pdf(candidate.pdf_url)
        if candidate.source == "pmc":
            return await self.pmc.download_pdf(candidate.pdf_url)
        return await self.manual.download_pdf(candidate.pdf_url)

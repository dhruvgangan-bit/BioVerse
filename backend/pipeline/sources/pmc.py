from __future__ import annotations

import re
from dataclasses import dataclass

import httpx

from config import Settings, get_settings
from pipeline.sources.security import download_public_pdf

EUROPE_PMC_SEARCH_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"


@dataclass
class PDFSourceResult:
    source: str
    source_id: str
    title: str
    url: str
    pdf_url: str


class PMCSource:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.timeout = self.settings.request_timeout_seconds

    async def search(self, query: str, max_results: int = 5) -> list[PDFSourceResult]:
        params = {
            "query": f"{query} AND OPEN_ACCESS:y AND HAS_PDF:y",
            "format": "json",
            "pageSize": max_results,
            "resultType": "core",
        }
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) BioGPT-RAG/1.0"}
        async with httpx.AsyncClient(timeout=self.timeout, headers=headers) as client:
            search_response = await client.get(EUROPE_PMC_SEARCH_URL, params=params)
            search_response.raise_for_status()
            payload = search_response.json()
            items = payload.get("resultList", {}).get("result", [])

        results: list[PDFSourceResult] = []
        for item in items:
            pmc_id = item.get("pmcid")
            if not pmc_id:
                raw_id = item.get("id", "")
                pmc_id = f"PMC{raw_id}" if not str(raw_id).startswith("PMC") else str(raw_id)

            title = item.get("title", "").strip().rstrip(".")
            title = re.sub(r"\s+", " ", title) or pmc_id

            # Find direct PDF url in fullTextUrlList or use rendered PDF endpoint
            full_text_urls = item.get("fullTextUrlList", {}).get("fullTextUrl", [])
            pdf_url = ""
            for u in full_text_urls:
                if u.get("documentStyle") == "pdf" and u.get("url"):
                    pdf_url = u["url"]
                    break

            if not pdf_url:
                pdf_url = f"https://europepmc.org/articles/{pmc_id}?pdf=render"

            article_url = f"https://europepmc.org/article/PMC/{pmc_id}"
            results.append(
                PDFSourceResult(
                    source="pmc",
                    source_id=pmc_id,
                    title=title,
                    url=article_url,
                    pdf_url=pdf_url,
                )
            )
        return results

    async def download_pdf(self, pdf_url: str) -> bytes:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) BioGPT-RAG/1.0"}
        return await download_public_pdf(
            pdf_url,
            timeout=self.timeout,
            max_bytes=self.settings.max_pdf_size_bytes,
            headers=headers,
        )

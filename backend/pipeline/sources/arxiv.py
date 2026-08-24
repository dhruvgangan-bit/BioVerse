from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

import httpx

from config import Settings, get_settings
from pipeline.sources.security import download_public_pdf

ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}
ARXIV_ID_PATTERN = re.compile(r"arxiv\.org\/abs\/([\w.\-]+)", re.IGNORECASE)


@dataclass
class PDFSourceResult:
    source: str
    source_id: str
    title: str
    url: str
    pdf_url: str


class ArxivSource:
    API_URL = "https://export.arxiv.org/api/query"

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.timeout = self.settings.request_timeout_seconds

    async def search(self, query: str, max_results: int = 5) -> list[PDFSourceResult]:
        params = {
            "search_query": f"all:{query}",
            "start": 0,
            "max_results": max_results,
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(self.API_URL, params=params)
            response.raise_for_status()
            return self._parse_feed(response.text)

    def _parse_feed(self, xml_text: str) -> list[PDFSourceResult]:
        root = ET.fromstring(xml_text)
        results: list[PDFSourceResult] = []

        for entry in root.findall("atom:entry", ATOM_NS):
            raw_id = (entry.findtext("atom:id", default="", namespaces=ATOM_NS) or "").strip()
            if "/abs/" not in raw_id:
                continue
            arxiv_id = raw_id.split("/abs/", 1)[-1].strip()
            clean_id = re.sub(r"v\d+$", "", arxiv_id)
            title = (entry.findtext("atom:title", default="", namespaces=ATOM_NS) or "").strip()
            title = re.sub(r"\s+", " ", title)

            abs_url = f"https://arxiv.org/abs/{clean_id}"
            pdf_url = f"https://arxiv.org/pdf/{clean_id}.pdf"

            for link in entry.findall("atom:link", ATOM_NS):
                if link.get("title") == "pdf" or link.get("type") == "application/pdf":
                    href = link.get("href", "")
                    if href:
                        pdf_url = href.replace("http://", "https://")
                        if not pdf_url.endswith(".pdf"):
                            pdf_url = f"{pdf_url}.pdf"
                        break

            results.append(
                PDFSourceResult(
                    source="arxiv",
                    source_id=clean_id,
                    title=title or clean_id,
                    url=abs_url,
                    pdf_url=pdf_url,
                )
            )
        return results

    async def download_pdf(self, pdf_url: str) -> bytes:
        return await download_public_pdf(
            pdf_url,
            timeout=self.timeout,
            max_bytes=self.settings.max_pdf_size_bytes,
        )

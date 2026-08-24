from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlparse

from config import Settings, get_settings
from pipeline.sources.security import download_public_pdf, validate_public_https_url


@dataclass
class PDFSourceResult:
    source: str
    source_id: str
    title: str
    url: str
    pdf_url: str


class ManualURLSource:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.timeout = self.settings.request_timeout_seconds

    def build_result(self, url: str) -> PDFSourceResult:
        validate_public_https_url(url)
        parsed = urlparse(url)
        filename = parsed.path.rsplit("/", 1)[-1] or "manual.pdf"
        source_id = re.sub(r"[^a-zA-Z0-9._-]", "_", filename)[:120]
        return PDFSourceResult(
            source="manual",
            source_id=source_id,
            title=filename,
            url=url,
            pdf_url=url,
        )

    async def download_pdf(self, pdf_url: str) -> bytes:
        return await download_public_pdf(
            pdf_url,
            timeout=self.timeout,
            max_bytes=self.settings.max_pdf_size_bytes,
        )

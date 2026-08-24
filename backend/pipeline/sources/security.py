from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import httpx


MAX_REDIRECTS = 3
PDF_CONTENT_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/octet-stream",
}


def validate_public_https_url(url: str) -> None:
    """Reject URLs that could target local or private network services."""
    parsed = urlparse(url)
    if parsed.scheme.lower() != "https":
        raise ValueError("Only HTTPS PDF URLs are allowed")
    if not parsed.hostname:
        raise ValueError("PDF URL must include a hostname")
    if parsed.username or parsed.password:
        raise ValueError("PDF URL must not include credentials")

    host = parsed.hostname.rstrip(".")
    if host.lower() == "localhost":
        raise ValueError("Localhost URLs are not allowed")

    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)}
    except socket.gaierror as exc:
        raise ValueError("PDF URL hostname could not be resolved") from exc

    if not addresses:
        raise ValueError("PDF URL hostname did not resolve to an address")

    for address in addresses:
        ip_address = ipaddress.ip_address(address)
        if not ip_address.is_global:
            raise ValueError("PDF URL must resolve only to public internet addresses")


async def download_public_pdf(
    url: str,
    *,
    timeout: float,
    max_bytes: int,
    headers: dict[str, str] | None = None,
) -> bytes:
    """Download a bounded PDF after validating the initial URL and every redirect."""
    if max_bytes <= 0:
        raise ValueError("Maximum PDF size must be positive")

    current_url = url
    async with httpx.AsyncClient(
        timeout=timeout,
        follow_redirects=False,
        headers=headers,
        trust_env=False,
    ) as client:
        for _ in range(MAX_REDIRECTS + 1):
            validate_public_https_url(current_url)
            async with client.stream("GET", current_url) as response:
                if response.is_redirect:
                    location = response.headers.get("location")
                    if not location:
                        raise ValueError("PDF URL returned a redirect without a location")
                    current_url = urljoin(current_url, location)
                    continue

                response.raise_for_status()
                content_length = response.headers.get("content-length")
                if content_length and int(content_length) > max_bytes:
                    raise ValueError(f"PDF exceeds the {max_bytes // (1024 * 1024)} MB size limit")

                content_type = response.headers.get("content-type", "").split(";", 1)[0].lower()
                if content_type and content_type not in PDF_CONTENT_TYPES:
                    raise ValueError("URL did not return a PDF")

                body = bytearray()
                async for chunk in response.aiter_bytes():
                    body.extend(chunk)
                    if len(body) > max_bytes:
                        raise ValueError(f"PDF exceeds the {max_bytes // (1024 * 1024)} MB size limit")

                if not body.startswith(b"%PDF-"):
                    raise ValueError("Downloaded file is not a valid PDF")
                return bytes(body)

    raise ValueError(f"PDF URL exceeded the redirect limit of {MAX_REDIRECTS}")

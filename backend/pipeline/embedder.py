from __future__ import annotations

from math import isfinite

import httpx
from google import genai
from google.genai import types

from config import Settings, get_settings


class CloudflareEmbedder:
    model = "@cf/baai/bge-m3"
    dimensions = 1024

    def __init__(self, settings: Settings) -> None:
        if not settings.cloudflare_account_id or not settings.cloudflare_api_token:
            raise ValueError("CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN are required for BGE-M3")
        self.url = (
            "https://api.cloudflare.com/client/v4/accounts/"
            f"{settings.cloudflare_account_id}/ai/v1/embeddings"
        )
        self.headers = {"Authorization": f"Bearer {settings.cloudflare_api_token}"}
        self.timeout = settings.request_timeout_seconds

    def embed_query(self, query: str) -> list[float]:
        return self.embed_batch([query])[0]

    def embed_batch(self, texts: list[str], batch_size: int = 16) -> list[list[float]]:
        vectors: list[list[float]] = []
        with httpx.Client(timeout=self.timeout, headers=self.headers) as client:
            for start in range(0, len(texts), batch_size):
                batch = texts[start:start + batch_size]
                response = client.post(self.url, json={"model": self.model, "input": batch})
                if response.status_code == 429:
                    raise RuntimeError("Cloudflare embedding limit reached. Try again later.")
                if response.is_error:
                    raise RuntimeError(f"Cloudflare embedding request failed (HTTP {response.status_code})")
                items = sorted(response.json().get("data", []), key=lambda item: item["index"])
                if [item["index"] for item in items] != list(range(len(batch))):
                    raise RuntimeError("Cloudflare returned an incomplete embedding batch")
                for item in items:
                    vector = item["embedding"]
                    if len(vector) != self.dimensions or not all(isfinite(value) for value in vector):
                        raise RuntimeError("Cloudflare returned an invalid BGE-M3 vector")
                    vectors.append(vector)
        return vectors


def get_embedder(settings: Settings) -> GeminiEmbedder | CloudflareEmbedder:
    if settings.embedding_provider == "cloudflare":
        return CloudflareEmbedder(settings)
    return GeminiEmbedder(settings)


class GeminiEmbedder:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        if not self.settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY is required for embeddings")
        self.client = genai.Client(api_key=self.settings.gemini_api_key)
        self.model = self.settings.embedding_model

    def embed_text(self, text: str) -> list[float]:
        result = self.client.models.embed_content(
            model=self.model,
            contents=text,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_DOCUMENT",
                output_dimensionality=self.settings.embedding_dimensions,
            ),
        )
        if not result.embeddings:
            raise RuntimeError("Gemini embedding API returned no embedding")
        return list(result.embeddings[0].values)

    def embed_query(self, query: str) -> list[float]:
        result = self.client.models.embed_content(
            model=self.model,
            contents=query,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_QUERY",
                output_dimensionality=self.settings.embedding_dimensions,
            ),
        )
        if not result.embeddings:
            raise RuntimeError("Gemini embedding API returned no embedding")
        return list(result.embeddings[0].values)

    def embed_batch(self, texts: list[str], batch_size: int = 50) -> list[list[float]]:
        if not texts:
            return []

        all_embeddings: list[list[float]] = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            result = self._embed_batch_with_retry(batch)
            if not result.embeddings or len(result.embeddings) != len(batch):
                raise RuntimeError("Gemini embedding API returned invalid embedding batch count")
            all_embeddings.extend([list(emb.values) for emb in result.embeddings])
        return all_embeddings

    def _embed_batch_with_retry(self, batch: list[str], max_retries: int = 5) -> types.EmbedContentResponse:
        import re
        import time
        last_exc: Exception | None = None
        for attempt in range(max_retries):
            try:
                return self.client.models.embed_content(
                    model=self.model,
                    contents=batch,
                    config=types.EmbedContentConfig(
                        task_type="RETRIEVAL_DOCUMENT",
                        output_dimensionality=self.settings.embedding_dimensions,
                    ),
                )
            except Exception as exc:
                last_exc = exc
                error_text = str(exc)
                if "429" in error_text or "RESOURCE_EXHAUSTED" in error_text:
                    retry_after = re.search(r"retry in ([0-9.]+)s", error_text, re.IGNORECASE)
                    sleep_time = float(retry_after.group(1)) + 1 if retry_after else 2.0 * (attempt + 1)
                    time.sleep(sleep_time)
                else:
                    raise
        raise RuntimeError(f"Failed to embed batch after {max_retries} attempts: {last_exc}") from last_exc

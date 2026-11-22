from __future__ import annotations

from google import genai
from google.genai import types

from config import Settings, get_settings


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

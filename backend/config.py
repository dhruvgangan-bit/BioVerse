from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    supabase_url: str = ""
    supabase_service_key: str = ""

    gemini_api_key: str = ""
    groq_api_key: str = ""

    llm_provider: str = "gemini"  # "gemini" | "groq" | "cloudflare"

    chunk_size_words: int = 500
    chunk_overlap_words: int = 50
    rag_top_k: int = 5
    rag_similarity_threshold: float = 0.5

    embedding_model: str = "gemini-embedding-001"
    embedding_dimensions: int = 768
    embedding_provider: Literal["gemini", "cloudflare"] = "gemini"
    cloudflare_account_id: str = ""
    cloudflare_api_token: str = ""
    bge_m3_similarity_threshold: float = 0.5

    groq_model: str = "llama-3.3-70b-versatile"
    gemini_model: str = "gemini-3.6-flash"
    cloudflare_answer_model: str = "@cf/google/gemma-4-26b-a4b-it"

    scrape_max_papers: int = 5
    request_timeout_seconds: float = 60.0
    max_pdf_size_bytes: int = 20 * 1024 * 1024
    chat_rate_limit_per_minute: int = 20
    scrape_rate_limit_per_10_minutes: int = 5
    cors_origins: str = "http://localhost:8501"

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [origin.strip().rstrip("/") for origin in self.cors_origins.split(",") if origin.strip()]
        if not origins or "*" in origins:
            raise ValueError("CORS_ORIGINS must contain one or more explicit origins")
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator

from google import genai
from groq import Groq

from config import Settings, get_settings
from rag.prompt import SYSTEM_PROMPT, build_context_block, build_user_prompt
from pipeline.store import MatchedChunk


class AnswerGenerator:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        provider = self.settings.llm_provider.lower()
        if provider not in {"groq", "gemini"}:
            raise ValueError("LLM_PROVIDER must be 'groq' or 'gemini'")
        self.provider = provider

        if self.provider == "groq":
            if not self.settings.groq_api_key:
                raise ValueError("GROQ_API_KEY is required when LLM_PROVIDER=groq")
            self.groq_client = Groq(api_key=self.settings.groq_api_key)
        else:
            if not self.settings.gemini_api_key:
                raise ValueError("GEMINI_API_KEY is required when LLM_PROVIDER=gemini")
            self.gemini_client = genai.Client(api_key=self.settings.gemini_api_key)

    def stream_answer(
        self,
        question: str,
        chunks: list[MatchedChunk],
        document_titles: dict[str, str | None],
    ) -> Iterator[str]:
        context_block = build_context_block(chunks, document_titles)
        user_prompt = build_user_prompt(question, context_block)

        if self.provider == "groq":
            yield from self._stream_groq(user_prompt)
        else:
            yield from self._stream_gemini(user_prompt)

    async def stream_answer_async(
        self,
        question: str,
        chunks: list[MatchedChunk],
        document_titles: dict[str, str | None],
    ) -> AsyncIterator[str]:
        for token in self.stream_answer(question, chunks, document_titles):
            yield token

    def _stream_groq(self, user_prompt: str) -> Iterator[str]:
        stream = self.groq_client.chat.completions.create(
            model=self.settings.groq_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            stream=True,
            temperature=0.2,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta.content if chunk.choices else None
            if delta:
                yield delta

    def _stream_gemini(self, user_prompt: str) -> Iterator[str]:
        response = self.gemini_client.models.generate_content_stream(
            model=self.settings.gemini_model,
            contents=f"{SYSTEM_PROMPT}\n\n{user_prompt}",
        )
        for event in response:
            if event.text:
                yield event.text

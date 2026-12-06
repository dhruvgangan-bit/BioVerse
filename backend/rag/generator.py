from __future__ import annotations

import json
from collections.abc import AsyncIterator, Iterator

import httpx
from google import genai
from groq import Groq
from starlette.concurrency import iterate_in_threadpool

from config import Settings, get_settings
from rag.prompt import SYSTEM_PROMPT, build_context_block, build_user_prompt
from pipeline.store import MatchedChunk


class AnswerGenerator:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        provider = self.settings.llm_provider.lower()
        if provider not in {"groq", "gemini", "cloudflare"}:
            raise ValueError("LLM_PROVIDER must be 'groq', 'gemini', or 'cloudflare'")
        self.provider = provider

        if self.provider == "groq":
            if not self.settings.groq_api_key:
                raise ValueError("GROQ_API_KEY is required when LLM_PROVIDER=groq")
            self.chat_client = Groq(api_key=self.settings.groq_api_key)
            self.chat_model = self.settings.groq_model
        elif self.provider == "cloudflare":
            if not self.settings.cloudflare_account_id or not self.settings.cloudflare_api_token:
                raise ValueError("CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN are required for Cloudflare answers")
            self.cloudflare_url = (
                "https://api.cloudflare.com/client/v4/accounts/"
                f"{self.settings.cloudflare_account_id}/ai/run/{self.settings.cloudflare_answer_model}"
            )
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

        if self.provider == "gemini":
            yield from self._stream_gemini(user_prompt)
        elif self.provider == "cloudflare":
            yield from self._stream_cloudflare(user_prompt)
        else:
            yield from self._stream_chat_completion(user_prompt)

    async def stream_answer_async(
        self,
        question: str,
        chunks: list[MatchedChunk],
        document_titles: dict[str, str | None],
    ) -> AsyncIterator[str]:
        async for token in iterate_in_threadpool(self.stream_answer(question, chunks, document_titles)):
            yield token

    def _stream_chat_completion(self, user_prompt: str) -> Iterator[str]:
        stream = self.chat_client.chat.completions.create(
            model=self.chat_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            stream=True,
            temperature=0.2,
        )
        try:
            for chunk in stream:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if delta:
                    yield delta
        finally:
            stream.close()

    def _stream_cloudflare(self, user_prompt: str) -> Iterator[str]:
        payload = {
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "stream": True,
        }
        try:
            with httpx.stream(
                "POST", self.cloudflare_url, json=payload,
                headers={"Authorization": f"Bearer {self.settings.cloudflare_api_token}"},
                timeout=self.settings.request_timeout_seconds,
            ) as response:
                if response.is_error:
                    response.read()
                    raise self._cloudflare_error(response)

                emitted = False
                for line in response.iter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    event = json.loads(data)
                    if event.get("error") or event.get("errors"):
                        raise RuntimeError("Cloudflare interrupted the answer stream.")
                    choices = event.get("choices") or []
                    token = choices[0].get("delta", {}).get("content") if choices else event.get("response")
                    if isinstance(token, str) and token:
                        emitted = True
                        yield token
                if not emitted:
                    raise RuntimeError("Cloudflare returned an empty answer stream.")
        except (httpx.RequestError, json.JSONDecodeError) as exc:
            raise RuntimeError("Could not read the Cloudflare answer stream.") from exc

    @staticmethod
    def _cloudflare_error(response: httpx.Response) -> RuntimeError:
        if response.status_code == 429:
            return RuntimeError("Cloudflare answer limit reached. Try again later.")
        try:
            errors = response.json().get("errors", [])
        except (ValueError, AttributeError):
            errors = []
        codes = [str(error["code"]) for error in errors or [] if isinstance(error, dict) and isinstance(error.get("code"), int)]
        detail = f", Cloudflare code {', '.join(codes)}" if codes else ""
        return RuntimeError(f"Cloudflare answer request failed (HTTP {response.status_code}{detail}).")

    def _stream_gemini(self, user_prompt: str) -> Iterator[str]:
        response = self.gemini_client.models.generate_content_stream(
            model=self.settings.gemini_model,
            contents=f"{SYSTEM_PROMPT}\n\n{user_prompt}",
        )
        for event in response:
            if event.text:
                yield event.text

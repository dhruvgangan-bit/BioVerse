from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from config import get_settings
from rag.citations import source_list
from rag.generator import AnswerGenerator
from rag.retriever import ContextRetriever
from security.rate_limit import SlidingWindowRateLimiter, enforce_rate_limit

router = APIRouter(prefix="/api", tags=["chat"])
settings = get_settings()
chat_rate_limiter = SlidingWindowRateLimiter(
    settings.chat_rate_limit_per_minute,
    window_seconds=60,
)


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=4000)


@router.post("/chat")
async def chat_stream(payload: ChatRequest, request: Request) -> EventSourceResponse:
    await enforce_rate_limit(request, chat_rate_limiter)
    async def event_generator() -> AsyncIterator[dict[str, str]]:
        try:
            retriever = ContextRetriever(settings)
            generator = AnswerGenerator(settings)

            context = await asyncio.to_thread(retriever.retrieve, payload.question)

            answer = []
            async for token in generator.stream_answer_async(
                payload.question,
                context.chunks,
                context.document_titles,
            ):
                answer.append(token)
                yield {"data": json.dumps({"token": token})}

            sources = source_list("".join(answer), context.chunks, context.documents)
            if sources:
                yield {"data": json.dumps({"token": sources})}

            yield {"data": json.dumps({"done": True})}
        except Exception as exc:  # noqa: BLE001 - stream error to client
            yield {"data": json.dumps({"error": str(exc)})}

    return EventSourceResponse(event_generator())

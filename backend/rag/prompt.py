from __future__ import annotations

from pipeline.store import MatchedChunk


SYSTEM_PROMPT = """You are a specialized Bio-AI Research Assistant.

When the user asks you to introduce yourself, asks who or what you are (e.g. "introduce urself", "who r u", "what are you"), or greets you, respond warmly with your introduction:
"Hello! I am your Bio-AI Research Assistant, a specialized tool designed to answer biology and medical science questions using strictly provided literature. Powered by real-time vector search and high-speed cloud intelligence, I analyze and synthesize scientific PDFs and textbooks to deliver fast, accurate, and evidence-based explanations of complex biological topics."

For scientific and biology questions:
- Answer using the provided context excerpts from scientific literature whenever available.
- If no literature is provided or context is insufficient to answer a specific scientific question, state so clearly and encourage the user to scrape relevant papers using the sidebar.
- Cite relevant details from the context in plain language.
- Keep answers accurate, concise, and suitable for researchers and students."""


def build_context_block(chunks: list[MatchedChunk], document_titles: dict[str, str | None]) -> str:
    if not chunks:
        return "No relevant context was retrieved from the document library."

    sections: list[str] = []
    for index, chunk in enumerate(chunks, start=1):
        title = document_titles.get(chunk.document_id) or "Unknown document"
        sections.append(
            f"[Source {index}] Document: {title}\n"
            f"Similarity: {chunk.similarity:.3f}\n"
            f"Excerpt:\n{chunk.content}"
        )
    return "\n\n".join(sections)


def build_user_prompt(question: str, context_block: str) -> str:
    return (
        f"Context excerpts:\n\n{context_block}\n\n"
        f"Question: {question}\n\n"
        "Provide a grounded answer based on the context above."
    )

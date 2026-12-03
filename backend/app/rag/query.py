from collections.abc import AsyncIterator
from typing import Any

from app.llm.base import ChatMessage, LLMProvider
from app.rag.store import query_collection


async def stream_query(question: str, llm: LLMProvider, n_results: int = 5) -> AsyncIterator[dict[str, Any]]:
    """Retrieve relevant chunks, then stream the answer.

    Yields one ``{"type": "sources", ...}`` event first, then ``{"type": "token", ...}`` events.
    """
    embeddings = await llm.embed([question])
    question_embedding = embeddings[0]

    chunks = query_collection(question_embedding, n_results=n_results)

    yield {"type": "sources", "sources": chunks}

    context_parts = [f"[{i + 1}] {chunk['text']}" for i, chunk in enumerate(chunks)]
    context = "\n\n".join(context_parts)

    system_prompt = (
        "You are a helpful assistant. Answer the user's question based on the following context. "
        "Cite relevant sources using their bracket numbers like [1], [2], etc.\n\n"
        f"Context:\n{context}"
    )

    messages = [
        ChatMessage(role="system", content=system_prompt),
        ChatMessage(role="user", content=question),
    ]

    async for chunk in llm.stream_chat(messages):
        yield {"type": "token", "content": chunk}

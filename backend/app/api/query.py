import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.llm import LLMProvider, get_provider
from app.rag.query import stream_query

router = APIRouter()


class QueryRequest(BaseModel):
    question: str


def _sse(event: dict) -> str:
    # JSON-encode every event so newlines inside tokens can't break SSE framing.
    return f"data: {json.dumps(event)}\n\n"


@router.post("/query", response_class=StreamingResponse)
async def query(request: QueryRequest, llm: LLMProvider = Depends(get_provider)) -> StreamingResponse:
    """Answer a question over the stored documents as a Server-Sent Events stream.

    Events (JSON in each ``data:`` line): ``sources`` first, then ``token`` events,
    ``error`` if something fails, and always ``done`` last.
    """
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    async def event_stream():
        try:
            async for event in stream_query(request.question, llm):
                yield _sse(event)
        except Exception as e:
            yield _sse({"type": "error", "message": str(e)})
        finally:
            yield _sse({"type": "done"})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )

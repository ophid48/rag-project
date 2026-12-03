import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.llm import get_provider
from app.rag.query import stream_query

router = APIRouter()


class QueryRequest(BaseModel):
    question: str


def get_llm():
    return get_provider()


@router.post("/query")
async def query(request: QueryRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    llm = get_llm()

    def sse(event: dict) -> str:
        # JSON-encode every event so newlines inside tokens can't break SSE framing.
        return f"data: {json.dumps(event)}\n\n"

    async def event_stream():
        try:
            async for event in stream_query(request.question, llm):
                yield sse(event)
        except Exception as e:
            yield sse({"type": "error", "message": str(e)})
        finally:
            yield sse({"type": "done"})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )

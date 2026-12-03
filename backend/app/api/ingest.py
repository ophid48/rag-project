from fastapi import APIRouter, Depends, HTTPException, UploadFile
from pydantic import BaseModel

from app.llm import LLMProvider, get_provider
from app.rag.ingest import DuplicateDocumentError, IngestError, ingest_file

router = APIRouter()

ALLOWED_EXTENSIONS = {".txt", ".pdf"}
MAX_SIZE_BYTES = 20 * 1024 * 1024  # 20 MB


class IngestResponse(BaseModel):
    doc_id: str
    chunks_stored: int


@router.post("/ingest", response_model=IngestResponse)
async def ingest(file: UploadFile, llm: LLMProvider = Depends(get_provider)) -> IngestResponse:
    """Extract, chunk, embed and store an uploaded .txt or .pdf file."""
    filename = file.filename or ""
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}. Allowed: {ALLOWED_EXTENSIONS}")

    file_bytes = await file.read()
    if len(file_bytes) > MAX_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 20 MB limit")

    try:
        result = await ingest_file(file_bytes, filename, llm)
    except DuplicateDocumentError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    except IngestError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingest failed: {e}") from e

    return IngestResponse(**result)

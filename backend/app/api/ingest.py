from fastapi import APIRouter, HTTPException, UploadFile

from app.llm import get_provider
from app.rag.ingest import IngestError, ingest_file

router = APIRouter()

ALLOWED_EXTENSIONS = {".txt", ".pdf"}
MAX_SIZE_BYTES = 20 * 1024 * 1024  # 20 MB


def get_llm():
    return get_provider()


@router.post("/ingest")
async def ingest(file: UploadFile):
    filename = file.filename or ""
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}. Allowed: {ALLOWED_EXTENSIONS}")

    file_bytes = await file.read()
    if len(file_bytes) > MAX_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 20 MB limit")

    llm = get_llm()
    try:
        result = await ingest_file(file_bytes, filename, llm)
    except IngestError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        err = str(e)
        if "already exists" in err or "duplicate" in err.lower():
            raise HTTPException(status_code=409, detail="Document already ingested")
        raise HTTPException(status_code=500, detail=f"Ingest failed: {err}")

    return result

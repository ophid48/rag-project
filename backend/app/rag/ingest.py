import hashlib
import io

from app.llm.base import LLMProvider
from app.rag.store import add_documents


def _extract_text(file_bytes: bytes, filename: str) -> str:
    if filename.lower().endswith(".pdf"):
        import pypdf

        reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    return file_bytes.decode("utf-8")


def _chunk_text(text: str, size: int = 1000, overlap: int = 200) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        chunks.append(text[start:end])
        start += size - overlap
    return chunks


async def ingest_file(file_bytes: bytes, filename: str, llm: LLMProvider) -> dict:
    doc_id = hashlib.md5(file_bytes).hexdigest()
    text = _extract_text(file_bytes, filename)
    chunks = _chunk_text(text)

    embeddings = await llm.embed(chunks)

    ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
    metadatas = [{"filename": filename, "doc_id": doc_id, "chunk_index": i} for i in range(len(chunks))]

    add_documents(ids=ids, texts=chunks, embeddings=embeddings, metadatas=metadatas)

    return {"doc_id": doc_id, "chunks_stored": len(chunks)}

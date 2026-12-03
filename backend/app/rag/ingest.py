import hashlib
import io

from app.llm.base import LLMProvider
from app.rag.store import add_documents, document_exists


class IngestError(ValueError):
    """The uploaded file can't be ingested; the message is safe to show to the user."""


class DuplicateDocumentError(IngestError):
    """A file with identical content has already been ingested."""


def _extract_text(file_bytes: bytes, filename: str) -> str:
    if filename.lower().endswith(".pdf"):
        import pypdf

        reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    try:
        # utf-8-sig also strips the BOM that Windows editors often add.
        return file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise IngestError("Text files must be UTF-8 encoded") from None


def _chunk_text(text: str, size: int = 1000, overlap: int = 200) -> list[str]:
    """Split text into fixed-size character windows that overlap by ``overlap``."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        chunks.append(text[start:end])
        start += size - overlap
    return chunks


async def ingest_file(file_bytes: bytes, filename: str, llm: LLMProvider) -> dict:
    """Chunk, embed and store a file. The doc_id is a hash of its content."""
    doc_id = hashlib.md5(file_bytes).hexdigest()
    # Chroma silently skips IDs that already exist, so check explicitly.
    if document_exists(doc_id):
        raise DuplicateDocumentError("Document already ingested")
    text = _extract_text(file_bytes, filename)
    if not text.strip():
        # Empty files and scanned (image-only) PDFs have nothing to embed.
        raise IngestError("No extractable text found in the file")
    chunks = _chunk_text(text)

    embeddings = await llm.embed(chunks)

    ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
    metadatas = [{"filename": filename, "doc_id": doc_id, "chunk_index": i} for i in range(len(chunks))]

    add_documents(ids=ids, texts=chunks, embeddings=embeddings, metadatas=metadatas)

    return {"doc_id": doc_id, "chunks_stored": len(chunks)}

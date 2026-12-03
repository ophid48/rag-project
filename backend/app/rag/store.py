from functools import lru_cache

import chromadb
from chromadb.config import Settings

from app.config import get_settings


@lru_cache
def _get_client(path: str) -> chromadb.ClientAPI:
    return chromadb.PersistentClient(path=path, settings=Settings(anonymized_telemetry=False))


def get_collection() -> chromadb.Collection:
    """Return the configured collection, creating it on first use."""
    settings = get_settings()
    client = _get_client(str(settings.chroma_dir))
    return client.get_or_create_collection(
        name=settings.chroma_collection,
        metadata={"hnsw:space": "cosine"},
    )


def document_exists(doc_id: str) -> bool:
    """Return True if any chunk of this document is already stored."""
    result = get_collection().get(where={"doc_id": doc_id}, limit=1, include=[])
    return bool(result["ids"])


def add_documents(
    ids: list[str],
    texts: list[str],
    embeddings: list[list[float]],
    metadatas: list[dict],
) -> None:
    """Store chunks with their precomputed embeddings."""
    collection = get_collection()
    collection.add(ids=ids, documents=texts, embeddings=embeddings, metadatas=metadatas)


def query_collection(
    embedding: list[float],
    n_results: int = 5,
) -> list[dict]:
    """Return the chunks closest to ``embedding``, best match first."""
    collection = get_collection()
    results = collection.query(
        query_embeddings=[embedding],
        n_results=n_results,
        include=["documents", "metadatas", "distances"],
    )
    output = []
    for i in range(len(results["ids"][0])):
        output.append(
            {
                "id": results["ids"][0][i],
                "text": results["documents"][0][i],
                "metadata": results["metadatas"][0][i],
                "distance": results["distances"][0][i],
            }
        )
    return output

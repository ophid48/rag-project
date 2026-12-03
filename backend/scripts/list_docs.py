"""List documents stored in Chroma.

Usage (from backend/, with the venv active):
    python -m scripts.list_docs            # one line per document
    python -m scripts.list_docs <doc_id>   # print that document's chunks
"""

import sys
from collections import defaultdict

from app.config import get_settings
from app.rag.store import get_collection


def main() -> None:
    # Windows consoles default to a legacy code page that can't print every filename.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    collection = get_collection()
    data = collection.get(include=["documents", "metadatas"])

    print(f"DB: {get_settings().chroma_dir}")
    print(f"Total chunks: {len(data['ids'])}\n")

    if len(sys.argv) > 1:
        doc_id = sys.argv[1]
        rows = [
            (m["chunk_index"], text)
            for m, text in zip(data["metadatas"], data["documents"], strict=True)
            if m["doc_id"] == doc_id
        ]
        for index, text in sorted(rows):
            print(f"--- chunk {index} ---\n{text}\n")
        if not rows:
            print(f"No document with doc_id {doc_id}")
        return

    docs: dict[str, dict] = defaultdict(lambda: {"filename": "", "chunks": 0})
    for m in data["metadatas"]:
        docs[m["doc_id"]]["filename"] = m["filename"]
        docs[m["doc_id"]]["chunks"] += 1

    for doc_id, info in docs.items():
        print(f"{doc_id}  {info['chunks']:>4} chunks  {info['filename']}")


if __name__ == "__main__":
    main()

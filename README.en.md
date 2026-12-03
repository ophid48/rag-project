# RAG Project

[日本語](README.md) | **English** | [Русский](README.ru.md)

[![CI](https://github.com/ophid48/rag-project/actions/workflows/ci.yml/badge.svg)](https://github.com/ophid48/rag-project/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15-black?logo=next.js)

Upload documents, search them with vector similarity, and get LLM answers with citations.

| Part | Stack |
| --- | --- |
| `backend/` | FastAPI, Python, Chroma, Ollama |
| `frontend/` | Next.js (App Router), TypeScript, Tailwind CSS |

![Chat answer with numbered citations and their source chunks](docs/screenshots/chat.png)

## Architecture

```mermaid
flowchart LR
    UI["Next.js UI<br/>/upload · /chat"] -- "POST /ingest" --> API["FastAPI"]
    UI -- "POST /query (SSE)" --> API
    API -- "embed · chat" --> OL["Ollama<br/>nomic-embed-text · llama3.1"]
    API -- "store · search" --> DB[("ChromaDB")]
```

## Prerequisites

- Python 3.10+ (tested with 3.10). Very new versions such as 3.15 fail to install because numpy has no prebuilt package for them yet.
- Node.js 20+
- [Ollama](https://ollama.com) running locally, with a chat model and an embedding model pulled:

```powershell
ollama pull llama3.1
ollama pull nomic-embed-text
```

`llama3.1` (8B) suits GPUs with 8 GB of VRAM or more. On a smaller GPU, pull `llama3.2` (3B) and change `OLLAMA_CHAT_MODEL` in `backend/.env`.

## Run the backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

Check it at http://localhost:8000/health and the API docs at http://localhost:8000/docs.

## Run the frontend

```powershell
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

Open http://localhost:3000. The page shows whether it can reach the backend.

## How it works

**Upload** (`POST /ingest`)

1. Extract text from the file (`.txt` or `.pdf`, max 20 MB).
2. Split it into 1000-character chunks with a 200-character overlap.
3. Embed each chunk with `nomic-embed-text`.
4. Store the chunks, vectors and filename in Chroma.

<img src="docs/screenshots/upload.png" alt="Upload page" width="600">

**Question** (`POST /query`)

1. Embed the question with the same model.
2. Fetch the 5 chunks closest in meaning from Chroma.
3. Put those chunks in the prompt, numbered `[1]`, `[2]`, ...
4. `llama3.1` writes the answer, streamed to the browser token by token over SSE.

## API

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Backend status and configured LLM provider |
| `POST` | `/ingest` | Upload a `.txt` or `.pdf` (multipart field `file`). `400` if unsupported or no text, `409` if already uploaded, `413` if over 20 MB |
| `POST` | `/query` | `{"question": "..."}` → Server-Sent Events stream |

Each `/query` event is one JSON object per `data:` line: `sources` first, then `token` events, `error` if something fails, and always `done` last.
Interactive docs: http://localhost:8000/docs

## Database

Chroma data lives in `backend/chroma_data/`. Original files are not kept, only the extracted text chunks and their vectors.

List stored documents (from `backend/`, with the venv active):

```powershell
python -m scripts.list_docs            # list documents
python -m scripts.list_docs <doc_id>   # show one document's chunks
```

To delete everything, stop the backend and delete the `backend/chroma_data` folder.

## Tests and linting

Backend tests use a fake LLM and a temporary Chroma directory, so they don't need Ollama.

```powershell
cd backend
pip install -r requirements-dev.txt
pytest
ruff check .
```

```powershell
cd frontend
npm run lint
npm run build
```

GitHub Actions runs all of these on every push and pull request.

## Layout

```
backend/
  app/
    main.py          FastAPI app, CORS, routers
    config.py        Settings loaded from .env
    api/             GET /health, POST /ingest, POST /query
    llm/             Swappable LLM provider interface (Ollama for now)
    rag/             Chunking, embedding, Chroma store
  tests/             pytest suite (fake LLM, temporary Chroma)
  scripts/
    list_docs.py     List stored documents
frontend/
  app/               Next.js App Router pages (/, /upload, /chat)
  lib/api.ts         Backend client
```

## Roadmap

- [x] Backend core: ingest (chunk, embed, store in Chroma) and a cited `/query` endpoint
- [x] Frontend: upload page and streaming chat UI with sources
- [x] Tests and CI
- [ ] Clickable citations in answers
- [ ] Docker Compose and sample documents

## License

[MIT](LICENSE)

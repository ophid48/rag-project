# RAG Project

[日本語](README.md) | [English](README.en.md) | **Русский**

[![CI](https://github.com/ophid48/rag-project/actions/workflows/ci.yml/badge.svg)](https://github.com/ophid48/rag-project/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15-black?logo=next.js)

Загружайте документы, ищите по ним с помощью векторного сходства и получайте ответы LLM со ссылками на источники.

| Часть | Стек |
| --- | --- |
| `backend/` | FastAPI, Python, Chroma, Ollama |
| `frontend/` | Next.js (App Router), TypeScript, Tailwind CSS |

![Ответ в чате с нумерованными ссылками и фрагментами-источниками](docs/screenshots/chat.png)

## Архитектура

```mermaid
flowchart LR
    UI["Next.js UI<br/>/upload · /chat"] -- "POST /ingest" --> API["FastAPI"]
    UI -- "POST /query (SSE)" --> API
    API -- "embed · chat" --> OL["Ollama<br/>nomic-embed-text · llama3.1"]
    API -- "store · search" --> DB[("ChromaDB")]
```

## Требования

- Python 3.10+ (проверено на 3.10). Самые новые версии, например 3.15, не устанавливаются: для них ещё нет готового пакета numpy.
- Node.js 20+
- Локально запущенный [Ollama](https://ollama.com) с загруженными чат-моделью и моделью эмбеддингов:

```powershell
ollama pull llama3.1
ollama pull nomic-embed-text
```

`llama3.1` (8B) подходит для видеокарт с 8 ГБ видеопамяти и больше. Если видеокарта слабее, загрузите `llama3.2` (3B) и измените `OLLAMA_CHAT_MODEL` в `backend/.env`.

## Запуск бэкенда

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

Проверка: http://localhost:8000/health, документация API: http://localhost:8000/docs.

## Запуск фронтенда

```powershell
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

Откройте http://localhost:3000. На странице видно, доступен ли бэкенд.

## Как это работает

**Загрузка** (`POST /ingest`)

1. Из файла (`.txt` или `.pdf`, до 20 МБ) извлекается текст.
2. Текст делится на фрагменты по 1000 символов с перекрытием 200 символов.
3. Каждый фрагмент превращается в вектор моделью `nomic-embed-text`.
4. Фрагменты, векторы и имя файла сохраняются в Chroma.

<img src="docs/screenshots/upload.png" alt="Страница загрузки" width="600">

**Вопрос** (`POST /query`)

1. Вопрос превращается в вектор той же моделью.
2. Из Chroma берутся 5 фрагментов, ближайших по смыслу.
3. Эти фрагменты вставляются в промпт с номерами `[1]`, `[2]`, ...
4. `llama3.1` пишет ответ, который передаётся в браузер по токенам через SSE.

## API

| Метод | Путь | Описание |
| --- | --- | --- |
| `GET` | `/health` | Состояние бэкенда и выбранный LLM-провайдер |
| `POST` | `/ingest` | Загрузка `.txt` или `.pdf` (multipart-поле `file`). `400`, если формат не поддерживается или в файле нет текста, `409`, если файл уже загружен, `413`, если больше 20 МБ |
| `POST` | `/query` | `{"question": "..."}` → поток Server-Sent Events |

Каждое событие `/query` — это JSON-объект в отдельной строке `data:`: сначала `sources`, затем события `token`, `error` при ошибке и в конце всегда `done`.
Интерактивная документация: http://localhost:8000/docs

## База данных

Данные Chroma хранятся в `backend/chroma_data/`. Исходные файлы не сохраняются, только извлечённые фрагменты текста и их векторы.

Список сохранённых документов (из `backend/`, с активированным venv):

```powershell
python -m scripts.list_docs            # список документов
python -m scripts.list_docs <doc_id>   # фрагменты одного документа
```

Чтобы удалить всё, остановите бэкенд и удалите папку `backend/chroma_data`.

## Тесты и линтеры

Тесты бэкенда используют фейковую LLM и временную папку Chroma, поэтому Ollama для них не нужна.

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

GitHub Actions запускает всё это при каждом push и pull request.

## Структура

```
backend/
  app/
    main.py          Приложение FastAPI, CORS, роутеры
    config.py        Настройки из .env
    api/             GET /health, POST /ingest, POST /query
    llm/             Сменяемый провайдер LLM (пока Ollama)
    rag/             Разбиение на фрагменты, эмбеддинги, хранилище Chroma
  tests/             тесты pytest (фейковая LLM, временная Chroma)
  scripts/
    list_docs.py     Список сохранённых документов
frontend/
  app/               Страницы Next.js App Router (/, /upload, /chat)
  lib/api.ts         Клиент для бэкенда
```

## План развития

- [x] Ядро бэкенда: загрузка (разбиение, эмбеддинги, сохранение в Chroma) и эндпоинт `/query` со ссылками на источники
- [x] Фронтенд: страница загрузки и чат с потоковыми ответами и источниками
- [x] Тесты и CI
- [ ] Кликабельные ссылки на источники в ответах
- [ ] Docker Compose и примеры документов

## Лицензия

[MIT](LICENSE)

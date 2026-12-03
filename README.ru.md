# RAG Project

[日本語](README.md) | [English](README.en.md) | **Русский**

Загружайте документы, ищите по ним с помощью векторного сходства и получайте ответы LLM со ссылками на источники.

| Часть | Стек |
| --- | --- |
| `backend/` | FastAPI, Python, Chroma, Ollama |
| `frontend/` | Next.js (App Router), TypeScript, Tailwind CSS |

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

**Вопрос** (`POST /query`)

1. Вопрос превращается в вектор той же моделью.
2. Из Chroma берутся 5 фрагментов, ближайших по смыслу.
3. Эти фрагменты вставляются в промпт с номерами `[1]`, `[2]`, ...
4. `llama3.1` пишет ответ, который передаётся в браузер по токенам через SSE.

## База данных

Данные Chroma хранятся в `backend/chroma_data/`. Исходные файлы не сохраняются, только извлечённые фрагменты текста и их векторы.

Список сохранённых документов (из `backend/`, с активированным venv):

```powershell
python -m scripts.list_docs            # список документов
python -m scripts.list_docs <doc_id>   # фрагменты одного документа
```

Чтобы удалить всё, остановите бэкенд и удалите папку `backend/chroma_data`.

## Структура

```
backend/
  app/
    main.py          Приложение FastAPI, CORS, роутеры
    config.py        Настройки из .env
    api/             GET /health, POST /ingest, POST /query
    llm/             Сменяемый провайдер LLM (пока Ollama)
    rag/             Разбиение на фрагменты, эмбеддинги, хранилище Chroma
  scripts/
    list_docs.py     Список сохранённых документов
frontend/
  app/               Страницы Next.js App Router (/, /upload, /chat)
  lib/api.ts         Клиент для бэкенда
```

## План развития

1. Ядро бэкенда: загрузка (разбиение, эмбеддинги, сохранение в Chroma) и эндпоинт `/query` со ссылками на источники
2. Фронтенд: страница загрузки и чат с потоковым ответом и кликабельными ссылками на источники
3. Подготовка демо: Docker Compose, примеры документов, скриншоты

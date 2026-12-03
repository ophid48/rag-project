# RAG Project

**日本語** | [English](README.en.md) | [Русский](README.ru.md)

[![CI](https://github.com/ophid48/rag-project/actions/workflows/ci.yml/badge.svg)](https://github.com/ophid48/rag-project/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15-black?logo=next.js)

ドキュメントをアップロードし、ベクトル類似度で検索して、引用付きの LLM 回答を得るアプリです。

| 部分 | 技術スタック |
| --- | --- |
| `backend/` | FastAPI、Python、Chroma、Ollama |
| `frontend/` | Next.js（App Router）、TypeScript、Tailwind CSS |

![番号付き引用と参照元チャンクを含むチャットの回答](docs/screenshots/chat.png)

## アーキテクチャ

```mermaid
flowchart LR
    UI["Next.js UI<br/>/upload · /chat"] -- "POST /ingest" --> API["FastAPI"]
    UI -- "POST /query (SSE)" --> API
    API -- "embed · chat" --> OL["Ollama<br/>nomic-embed-text · llama3.1"]
    API -- "store · search" --> DB[("ChromaDB")]
```

## 前提条件

- Python 3.10 以上（3.10 で動作確認済み）。3.15 のような最新バージョンは、numpy のビルド済みパッケージがまだないためインストールに失敗します。
- Node.js 20 以上
- ローカルで起動している [Ollama](https://ollama.com) と、チャットモデル・埋め込みモデル：

```powershell
ollama pull llama3.1
ollama pull nomic-embed-text
```

`llama3.1`（8B）は VRAM 8 GB 以上の GPU 向けです。GPU が小さい場合は `llama3.2`（3B）を pull し、`backend/.env` の `OLLAMA_CHAT_MODEL` を変更してください。

## バックエンドの起動

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

http://localhost:8000/health で動作を確認でき、API ドキュメントは http://localhost:8000/docs にあります。

## フロントエンドの起動

```powershell
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

http://localhost:3000 を開きます。トップページにバックエンドへ接続できるかどうかが表示されます。

## 仕組み

**アップロード**（`POST /ingest`）

1. ファイル（`.txt` または `.pdf`、最大 20 MB）からテキストを抽出します。
2. テキストを 1000 文字ごとのチャンクに分割します（200 文字の重なりあり）。
3. `nomic-embed-text` で各チャンクをベクトル化します。
4. チャンク、ベクトル、ファイル名を Chroma に保存します。

<img src="docs/screenshots/upload.png" alt="アップロードページ" width="600">

**質問**（`POST /query`）

1. 質問を同じモデルでベクトル化します。
2. Chroma から意味が最も近いチャンクを 5 つ取得します。
3. それらのチャンクを `[1]`、`[2]` … の番号付きでプロンプトに入れます。
4. `llama3.1` が回答を生成し、SSE でトークンごとにブラウザへストリーミングします。

## API

| メソッド | パス | 説明 |
| --- | --- | --- |
| `GET` | `/health` | バックエンドの状態と設定された LLM プロバイダー |
| `POST` | `/ingest` | `.txt` または `.pdf` をアップロード（multipart フィールド `file`）。非対応形式やテキストなしは `400`、アップロード済みは `409`、20 MB 超は `413` |
| `POST` | `/query` | `{"question": "..."}` → Server-Sent Events のストリーム |

`/query` の各イベントは `data:` 行ごとの JSON オブジェクトです。最初に `sources`、続いて `token`、失敗時は `error`、最後に必ず `done` が届きます。
対話型ドキュメント：http://localhost:8000/docs

## データベース

Chroma のデータは `backend/chroma_data/` に保存されます。元のファイルは保存されず、抽出されたテキストのチャンクとベクトルだけが保存されます。

保存済みドキュメントの確認（`backend/` で venv を有効にした状態で）：

```powershell
python -m scripts.list_docs            # ドキュメントの一覧
python -m scripts.list_docs <doc_id>   # 1 つのドキュメントのチャンクを表示
```

すべて削除するには、バックエンドを停止して `backend/chroma_data` フォルダを削除します。

## テストと Lint

バックエンドのテストはフェイクの LLM と一時的な Chroma ディレクトリを使うため、Ollama は不要です。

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

GitHub Actions がプッシュとプルリクエストのたびにこれらをすべて実行します。

## 構成

```
backend/
  app/
    main.py          FastAPI アプリ、CORS、ルーター
    config.py        .env から読み込む設定
    api/             GET /health、POST /ingest、POST /query
    llm/             差し替え可能な LLM プロバイダー（現在は Ollama）
    rag/             チャンク分割、埋め込み、Chroma ストア
  tests/             pytest テスト（フェイク LLM、一時的な Chroma）
  scripts/
    list_docs.py     保存済みドキュメントの一覧表示
frontend/
  app/               Next.js App Router のページ（/、/upload、/chat）
  lib/api.ts         バックエンドクライアント
```

## ロードマップ

- [x] バックエンドのコア：取り込み（チャンク分割、埋め込み、Chroma への保存）と引用付きの `/query` エンドポイント
- [x] フロントエンド：アップロードページと、参照元付きのストリーミングチャット UI
- [x] テストと CI
- [ ] 回答内のクリック可能な引用
- [ ] Docker Compose とサンプルドキュメント

## ライセンス

[MIT](LICENSE)

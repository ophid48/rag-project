# RAG Project

**日本語** | [English](README.en.md) | [Русский](README.ru.md)

ドキュメントをアップロードし、ベクトル類似度で検索して、引用付きの LLM 回答を得るアプリです。

| 部分 | 技術スタック |
| --- | --- |
| `backend/` | FastAPI、Python、Chroma、Ollama |
| `frontend/` | Next.js（App Router）、TypeScript、Tailwind CSS |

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

**質問**（`POST /query`）

1. 質問を同じモデルでベクトル化します。
2. Chroma から意味が最も近いチャンクを 5 つ取得します。
3. それらのチャンクを `[1]`、`[2]` … の番号付きでプロンプトに入れます。
4. `llama3.1` が回答を生成し、SSE でトークンごとにブラウザへストリーミングします。

## データベース

Chroma のデータは `backend/chroma_data/` に保存されます。元のファイルは保存されず、抽出されたテキストのチャンクとベクトルだけが保存されます。

保存済みドキュメントの確認（`backend/` で venv を有効にした状態で）：

```powershell
python -m scripts.list_docs            # ドキュメントの一覧
python -m scripts.list_docs <doc_id>   # 1 つのドキュメントのチャンクを表示
```

すべて削除するには、バックエンドを停止して `backend/chroma_data` フォルダを削除します。

## 構成

```
backend/
  app/
    main.py          FastAPI アプリ、CORS、ルーター
    config.py        .env から読み込む設定
    api/             GET /health、POST /ingest、POST /query
    llm/             差し替え可能な LLM プロバイダー（現在は Ollama）
    rag/             チャンク分割、埋め込み、Chroma ストア
  scripts/
    list_docs.py     保存済みドキュメントの一覧表示
frontend/
  app/               Next.js App Router のページ（/、/upload、/chat）
  lib/api.ts         バックエンドクライアント
```

## ロードマップ

1. バックエンドのコア：取り込み（チャンク分割、埋め込み、Chroma への保存）と引用付きの `/query` エンドポイント
2. フロントエンド：アップロードページと、クリック可能な引用付きのストリーミングチャット UI
3. デモの仕上げ：Docker Compose、サンプルドキュメント、スクリーンショット

# Backend — CloudDesk Tier-1 Support Chatbot

## Document injection (Phase 1)

Pipeline (no LangChain):

1. Load `knowledge_base/*.md` with plain Python
2. Chunk: split on `##` / `###`; recursive character split only if section > 1200 chars
3. Embed with OpenAI `text-embedding-3-small` (1024 dims)
4. Upsert vectors + metadata into Pinecone index `supervitychatbot`

```bash
python scripts/ingest_kb.py
python scripts/smoke_test_query.py
```

## Conversation memory (Phase 2)

Supabase table `public.messages` stores chat turns. Backend helpers:

- `save_turn(...)` — write user + assistant messages
- `get_conversation_history(conversation_id)` — read last N turns

Uses **service role** key on the server only (no Auth / Realtime).

```bash
python scripts/smoke_test_supabase.py
```

## Chat API (Phase 3)

Core loop: load history → classify → Pinecone RAG → answer or escalate → save.

```bash
pip install -r requirements.txt
python scripts/smoke_test_chat.py

# HTTP server (Swagger at http://127.0.0.1:8000/docs)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

`POST /chat` body:

```json
{ "message": "How do I reset my password?", "conversation_id": null }
```

## Setup

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # then fill keys
```

## Important: Pinecone index must match OpenAI vectors

This code upserts **your own OpenAI vectors** (dimension **1024**).

In the Pinecone console, if the index shows model **`llama-text-embed-v2`** (integrated embedding), it may **not** accept OpenAI vectors the way this code expects.

Create / use a **dense** index configured as:

| Setting | Value |
|---------|--------|
| Name | `supervitychatbot` (or update `.env`) |
| Dimensions | **1024** |
| Metric | cosine |
| Embedding | **Bring your own** (OpenAI), not Pinecone llama embed |

Then set `PINECONE_HOST` / `PINECONE_INDEX_NAME` in `backend/.env`.

## Security

Do not commit `backend/.env`. Rotate any keys that were pasted in chat.

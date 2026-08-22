# Supervity Support AI Employee (Problem 3)

Tier-1 triage chatbot branded as **Supervity** for a fictional SaaS help desk.

Classifies tickets → answers FAQs with RAG (Pinecone) → redirects out-of-scope politely → keeps conversation memory in Supabase.

---

## Tech stack and architecture — what we used and why

### Stack overview

| Layer | Technology | Why we chose it |
|-------|------------|-----------------|
| **Backend API** | FastAPI (Python) | Fast to build, clear REST endpoints, easy Swagger demo (`/docs`), great for AI orchestration without heavy frameworks |
| **Frontend** | React + Vite | Simple modern chat UI, hot reload, lightweight SPA for end-to-end demo |
| **LLM** | OpenAI `gpt-4o-mini` | Cheap/fast for classification + conversational rewriting of FAQ answers |
| **Embeddings** | OpenAI `text-embedding-3-small` (1024 dims) | Strong semantic search for a small KB; dimension matches our Pinecone index |
| **Vector DB (RAG)** | Pinecone | Managed vector search; easy ingest + top-k retrieval for grounded FAQ answers |
| **Conversation DB** | Supabase (Postgres only) | Simple persistence for chat history / memory; no Auth/Realtime needed |
| **Orchestration** | Plain Python (no LangChain) | Keeps the pipeline inspectable and easy to explain in a 5-minute demo |

### Architecture

#### Overall flow diagram

```
┌──────────────────────────────────────────────────────────────────┐
│                     React (Vite) Chat UI                         │
│  • Show full thread (chat history)                               │
│  • Send message + conversation_id                                │
│  • Display category / answer / escalate + reason / sources       │
└────────────────────────────┬─────────────────────────────────────┘
                             │  POST /chat
                             │  { message, conversation_id }
                             ▼
┌──────────────────────────────────────────────────────────────────┐
│                         FastAPI                                  │
│                                                                  │
│  1. Resolve conversation_id (create if missing)                  │
│  2. Load chat history from Supabase (memory)                     │
│  3. Classify message → billing | technical | account_access      │
│  4. Embed message → query Pinecone (RAG top-k)                   │
│  5. Confidence / out-of-scope gate                               │
│        │                                                         │
│        ├─ high confidence + in-scope                             │
│        │     → Answer using: history + retrieved KB chunks       │
│        │                                                         │
│        └─ low confidence OR out-of-scope                         │
│              → Escalate with visible reason                      │
│                                                                  │
│  6. Save user + assistant turns to Supabase (update memory)      │
│  7. Return JSON to UI                                            │
└───────────────┬───────────────────────────────┬──────────────────┘
                │                               │
                ▼                               ▼
┌───────────────────────────┐   ┌──────────────────────────────────┐
│         Pinecone          │   │            Supabase              │
│  Knowledge-base vectors   │   │  Conversation memory store       │
│  (FAQ chunks + metadata)  │   │  messages by conversation_id     │
└───────────────────────────┘   └──────────────────────────────────┘
```

#### Turn-by-turn sequence

```
User message
    │
    ▼
[Load history from Supabase]  ← conversation memory
    │
    ▼
[Classify category]
    │
    ▼
[Retrieve KB from Pinecone]   ← RAG
    │
    ▼
[Confidence gate]
    │
    ├── YES → [Generate grounded answer with history + KB]
    └── NO  → [Escalate + visible reason]
    │
    ▼
[Save both turns to Supabase] ← update chat history
    │
    ▼
[Return response → UI shows thread]
```

### Request flow (one chat turn)

1. UI sends `{ message, conversation_id }` to FastAPI  
2. Backend loads last **10** messages from Supabase (conversation memory)  
3. OpenAI classifies into `billing` / `technical` / `account_access` / `other`  
4. Query is embedded and searched in Pinecone (`top_k = 3`) — semantic RAG  
5. If `other` → polite support-only redirect  
6. If in-scope + chunks found → LLM rewrites a plain-text grounded answer  
7. Both user + assistant turns are saved to Supabase  

### Design tradeoffs (why this shape)

- **No LangChain:** fewer abstractions, easier to debug/explain; direct OpenAI + Pinecone calls are enough for this scope  
- **Pinecone over local FAISS:** managed, demo-friendly, clear RAG story for assessment  
- **Supabase only for messages:** avoids overbuilding auth/CRM; still proves conversation memory  
- **React talks only to FastAPI:** secrets (OpenAI/Pinecone/Supabase service role) stay on the server  
- **Plain-text answers:** UI stays user-friendly (no raw markdown `**` from docs)  

### Mapping to Problem 3 requirements

| Requirement | How the architecture delivers it |
|-------------|----------------------------------|
| Classify ≥ 3 categories | FastAPI + OpenAI classifier |
| FAQ answers via RAG | KB markdown → embeddings → Pinecone retrieve → grounded answer |
| Low-confidence / out-of-scope handling | `other` / no-match paths return a clear support-only redirect |
| Simple chat UI | React + Vite single chat page with multi-turn `conversation_id` |

---

## Features (assessment requirements)

1. **Classify** into `billing` / `technical` / `account_access` (+ `other`)
2. **RAG FAQ answers** grounded in `knowledge_base/`
3. **Out-of-scope handling** with a clear redirect (off-topic → support-only reply)
4. **Simple chat UI** with full thread + multi-turn `conversation_id` memory

## Project layout

```
knowledge_base/     # FAQ markdown (billing, technical, account_access)
backend/            # FastAPI + ingest/RAG/chat
frontend/           # React chat UI
```

## Setup

### 1) Backend

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Fill `backend/.env` with OpenAI, Pinecone, and Supabase keys.

**One-time KB ingest** (after Pinecone index is dense, 1024-dim, cosine):

```bash
python scripts/ingest_kb.py
python scripts/smoke_test_query.py
```

**Run API:**

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Swagger: http://127.0.0.1:8000/docs

### 2) Frontend

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

UI: http://127.0.0.1:5173  
`VITE_API_BASE_URL` should point at the FastAPI server (`http://127.0.0.1:8000`).

## How it works

```
User message
  → load last 10 messages (Supabase memory)
  → classify category (OpenAI)
  → semantic search top-3 chunks (Pinecone)
  → if category=other → polite support-only redirect
  → if in-scope + chunks retrieved → grounded plain-text answer
  → save both turns to Supabase
```

## Confidence threshold

| Setting | Value |
|---------|--------|
| `CONFIDENCE_THRESHOLD` | **0.20** (in `backend/.env`) |

Notes:
- Config default fallback is also **0.20** if the env var is missing.
- For in-scope categories (`billing` / `technical` / `account_access`), if Pinecone returns chunks the bot **answers from those chunks** (score is not used as a hard reject gate).
- RAG `top_k` = **3**; chat history = last **10** messages.

## Demo checklist

1. “How do I reset my password?” → `account_access` + answer + sources  
2. “What is your refund policy?” → `billing` + answer  
3. Follow-up: “And how long is the reset link valid?” → uses history  
4. Out-of-scope ask (e.g. politics/trivia) → polite support-only redirect  

## Assumptions

- Assistant brand is **Supervity**; KB FAQs describe the fictional product help content
- KB lives in-repo under `knowledge_base/`
- Confidence threshold **0.20**; RAG `top_k` **3**; history **10** messages
- Hybrid chunking: Markdown `##` sections, recursive split only if section &gt; 1200 chars
- Supabase is **conversation storage only** (service role on server)
- Frontend never talks to Pinecone/Supabase directly
- Answers are plain text (no markdown `**` in the UI)

## Scripts

| Script | Purpose |
|--------|---------|
| `backend/scripts/ingest_kb.py` | Inject KB into Pinecone |
| `backend/scripts/smoke_test_query.py` | Retrieval smoke-test |
| `backend/scripts/smoke_test_supabase.py` | Memory write/read smoke-test |
| `backend/scripts/smoke_test_chat.py` | Full chat pipeline smoke-test |

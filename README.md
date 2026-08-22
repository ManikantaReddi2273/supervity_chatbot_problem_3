# CloudDesk Support AI Employee (Problem 3)

Tier-1 triage chatbot for a fictional SaaS product (**CloudDesk**).

Classifies tickets → answers FAQs with RAG (Pinecone) → escalates with a visible reason when confidence is low → keeps conversation memory in Supabase.

## Stack

| Layer | Tech |
|-------|------|
| Frontend | React + Vite |
| Backend | FastAPI |
| Vector RAG | Pinecone + OpenAI `text-embedding-3-small` (1024) |
| Chat LLM | OpenAI `gpt-4o-mini` |
| Conversations | Supabase Postgres (`messages` table only) |

No LangChain. No auth. No agent dashboard.

## Features (assessment requirements)

1. **Classify** into `billing` / `technical` / `account_access` (+ `other`)
2. **RAG FAQ answers** grounded in `knowledge_base/`
3. **Escalate** on low confidence / out-of-scope with a **visible reason**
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
  → if score < 0.45 or category=other → escalate + reason
  → else grounded answer from history + KB
  → save both turns to Supabase
```

## Demo checklist

1. “How do I reset my password?” → `account_access` + answer + sources  
2. “What is your refund policy?” → `billing` + answer  
3. Follow-up: “And how long is the reset link valid?” → uses history  
4. Out-of-scope legal/competitor ask → escalate with visible reason  

## Assumptions

- Product is fictional **CloudDesk**
- KB lives in-repo under `knowledge_base/`
- Confidence threshold default **0.45**; RAG `top_k` **3**; history **10** messages
- Hybrid chunking: Markdown `##` sections, recursive split only if section &gt; 1200 chars
- Supabase is **conversation storage only** (service role on server)
- Frontend never talks to Pinecone/Supabase directly

## Scripts

| Script | Purpose |
|--------|---------|
| `backend/scripts/ingest_kb.py` | Inject KB into Pinecone |
| `backend/scripts/smoke_test_query.py` | Retrieval smoke-test |
| `backend/scripts/smoke_test_supabase.py` | Memory write/read smoke-test |
| `backend/scripts/smoke_test_chat.py` | Full chat pipeline smoke-test |

## Docs in this repo

- `PROBLEM_3_Customer_Support_AI_Employee.md`
- `TECH_STACK.md`
- `IMPLEMENTATION_PLAN.md`
- `backend/README.md`

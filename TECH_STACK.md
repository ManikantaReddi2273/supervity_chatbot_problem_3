# Tech Stack — Problem 3: Customer Support AI Employee

**Keep it simple.** One chat UI, one API, RAG + escalate. No auth, no users, no admin console.

**Problem brief:** `PROBLEM_3_Customer_Support_AI_Employee.md`

---

## Chosen Stack

| Layer | Technology | Role |
|-------|------------|------|
| **Backend** | FastAPI | Classify → retrieve → answer or escalate |
| **Frontend** | React.js + Vite | Simple chat UI |
| **Database** | Supabase (Postgres only) | Store conversations / messages |
| **Vector store** | Pinecone | RAG over the small knowledge base |

---

## What Each Piece Does

| Requirement | How |
|-------------|-----|
| Classify (billing / technical / account access) | FastAPI |
| Answer FAQs (RAG) | Pinecone retrieve → FastAPI answer |
| Escalate low-confidence / out-of-scope | FastAPI; show reason in chat |
| Chat UI | React + Vite |
| Save conversation history | Supabase only |

---

## Simple Architecture

```
React (Vite) chat
       │
       ▼
    FastAPI
    • classify
    • RAG (Pinecone)
    • answer or escalate + reason
    • save messages to Supabase
       │
       ├──► Pinecone  (KB vectors)
       └──► Supabase  (conversations only)
```

---

## Stack Rules (Keep Small)

### FastAPI
- One main chat endpoint
- Flow: classify → retrieve → answer **or** escalate with a visible reason
- No WebSockets, no multi-agent system

### React + Vite
- One chat page
- Show: category, answer or escalation + reason, optional sources
- Talks only to FastAPI

### Supabase
- **Only** for storing conversations / messages
- **No** Auth, no users, no Realtime, no Edge Functions, no tickets product
- One simple table (or two) is enough

### Pinecone
- Store KB chunk embeddings
- Top-k search for FAQ answers
- Similarity score can drive “low confidence → escalate”

---

## Suggested Repo Layout (Minimal)

```
/
├── backend/           # FastAPI
├── frontend/          # React + Vite
├── knowledge_base/    # Small FAQ docs → Pinecone
├── PROBLEM_3_...md
└── TECH_STACK.md
```

---

## Environment Variables

| Variable | Used by | Purpose |
|----------|---------|---------|
| `SUPABASE_URL` | FastAPI | Project URL |
| `SUPABASE_KEY` | FastAPI | Write conversations |
| `PINECONE_API_KEY` | FastAPI | Vector search |
| `PINECONE_INDEX_NAME` | FastAPI | KB index |
| `OPENAI_API_KEY` (or other LLM key) | FastAPI | Embeddings + answers |
| `VITE_API_BASE_URL` | React | Backend URL |

---

## Explicitly Out of Scope

- User accounts / login / roles
- Human agent dashboard
- Ticket CRM, queues, notifications
- Multi-tenant anything
- Extra services beyond the four tools above

---

## Quick Reference

| Need | Choice |
|------|--------|
| API | FastAPI |
| UI | React + Vite |
| Conversations DB | Supabase (storage only) |
| RAG | Pinecone |
| Complexity | **Simple by design** |

# Implementation Plan — Problem 3: Customer Support AI Employee

**Goal:** Deliver only the four functional requirements — classify, RAG FAQ answers, escalate with a visible reason, simple chat UI — while maintaining **conversation memory / chat history** across turns.  
**Stack:** FastAPI · React + Vite · Supabase (conversations only) · Pinecone  
**Briefs:** `PROBLEM_3_Customer_Support_AI_Employee.md` · `TECH_STACK.md`

Keep it simple. No auth, no users, no agent dashboard, no ticket CRM.

---

## Must deliver (every phase supports these)


| #   | Requirement                                                       | Done when                                                                 |
| --- | ----------------------------------------------------------------- | ------------------------------------------------------------------------- |
| 1   | Classify into ≥ 3 categories (billing, technical, account access) | Category returned + shown in UI                                           |
| 2   | Answer FAQs with RAG over a small KB                              | Answer grounded in retrieved chunks + sources                             |
| 3   | Escalate low-confidence / out-of-scope with visible reason        | `action: escalate` + reason in UI                                         |
| 4   | Simple chat UI end-to-end                                         | User can send a message and see the full response                         |
| 5   | **Conversation memory / chat history**                            | Follow-up replies use prior turns; history persists per `conversation_id` |




### Conversation memory rule (applies to every response)

While answering the user, the system **must maintain conversation memory / chat history**:

1. Each chat session has a stable `conversation_id`
2. Every user + assistant turn is **saved** to Supabase
3. On each new message, FastAPI **loads recent history** for that `conversation_id`
4. The LLM answer (or escalation phrasing) is generated **with that history in context**, so follow-ups like “what about refunds?” stay coherent
5. The React UI shows the full thread (not only the latest reply)

Keep memory simple: last N turns (e.g. 6–10 messages), not a complex long-term memory system.

---



## Overall flow diagram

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



### Turn-by-turn sequence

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

---



## Phase 1 — Knowledge Base + Pinecone

**Purpose:** Give RAG something real to retrieve (Req 2).

### Tasks

1. Create `knowledge_base/` with a few small FAQ docs for a fictional SaaS, e.g.:
  - `billing.md` — plans, refunds, invoices
  - `technical.md` — API errors, downtime, integrations
  - `account_access.md` — password reset, 2FA, lockouts
2. Write a one-time **ingest script** (backend):
  - Chunk each doc
  - Embed chunks
  - Upsert into **Pinecone** (include metadata: `source`, `category`, text)
3. Smoke-test: query Pinecone with a sample question and confirm relevant chunks return



### Exit criteria

- [x] Small KB exists and is readable
- [x] Vectors live in Pinecone
- [ ] Retrieval returns sensible top-k for a known FAQ

---



## Phase 2 — Supabase (Conversations + Memory Store)

**Purpose:** Persist chat turns so the backend can reload **conversation memory** on every request.

### Tasks

1. Create one simple table, e.g. `messages`:
  - `id`, `conversation_id`, `role` (`user` / `assistant`)
  - `content`, `category`, `action` (`answer` / `escalate`)
  - `confidence`, `escalation_reason`, `sources` (json/text), `created_at`
2. Add FastAPI helpers:
  - **Write:** insert user message + assistant reply after each turn
  - **Read:** fetch last N messages for a `conversation_id` (chat history / memory)
3. **Do not** add Auth, users, Realtime, or Edge Functions



### Exit criteria

- [ ] Table exists in Supabase
- [ ] Backend can write a message row
- [ ] Backend can read history by `conversation_id`
- [ ] Scope stays storage-only (conversations / memory)

---



## Phase 3 — FastAPI Core Loop

**Purpose:** Implement classify → retrieve → answer or escalate (Reqs 1–3), with **conversation memory** on every response.

### Tasks

1. Scaffold `backend/` with FastAPI + env config (`SUPABASE_*`, `PINECONE_*`, LLM key)
2. Implement **one main endpoint:** `POST /chat`
  - Input: `{ "message": "...", "conversation_id": "..." }` (conversation_id optional; generate if missing)
  - Pipeline:
  1. **Load history** from Supabase for this `conversation_id` (conversation memory)
  2. **Classify** → `billing` | `technical` | `account_access` (optional `other`)
  3. **Retrieve** top-k from Pinecone
  4. **Confidence gate**
    - High score + in-scope → grounded answer using **history + KB chunks**
    - Low score / out-of-scope → escalate + visible reason
  5. **Save** both turns to Supabase (update chat history)
3. Return a fixed response shape:

```json
{
  "conversation_id": "...",
  "category": "billing",
  "confidence": 0.81,
  "action": "answer",
  "answer": "...",
  "sources": ["billing.md#refunds"],
  "escalation_reason": null
}
```

1. Escalation rules (explicit, demo-friendly):


| Trigger                                | Example visible reason                              |
| -------------------------------------- | --------------------------------------------------- |
| Top similarity < threshold (e.g. 0.55) | `Low retrieval confidence (0.31 < 0.55)`            |
| No useful KB match / off-topic         | `Out of scope — no matching knowledge base content` |
| Optional: category `other`             | `Category unclear — escalating to human`            |


1. Prompt rules:
  - Answer **only** from retrieved context; otherwise escalate
  - Use **prior chat history** so follow-up questions stay coherent



### Exit criteria

- [ ] `/chat` classifies into ≥ 3 categories
- [ ] Happy-path FAQ returns grounded answer + sources
- [ ] Low-confidence / OOS returns escalate + reason
- [ ] Messages saved to Supabase
- [ ] Follow-up turns use loaded history (conversation memory works)
- [ ] Testable via curl / Swagger without UI

---



## Phase 4 — React + Vite Chat UI + Ship

**Purpose:** End-to-end chat (Req 4), visible history, and submission readiness.

### Tasks

1. Scaffold `frontend/` with Vite + React
2. One chat page:
  - Message list + input (**full thread = chat history in UI**)
  - Call `POST /chat` only (no direct Pinecone/Supabase from browser)
  - Show for each bot reply: **category**, **answer or escalate**, **escalation reason**, optional **sources**
  - Make escalation visually obvious (e.g. distinct banner/color)
3. Multi-turn memory: reuse `conversation_id` from the first response on every later message
4. README: setup, env vars, assumptions, how classify / RAG / escalate / **conversation memory** work
5. Demo checklist (record later):
  - Password/reset FAQ → `account_access` + answer
  - Billing FAQ → `billing` + answer
  - Follow-up that needs history (e.g. “and how long does that take?”)
  - Out-of-scope → escalate + visible reason



### Exit criteria

- [ ] User can chat end-to-end in the browser
- [ ] Category, answer/escalate, and reason are visible
- [ ] Chat history is visible and follow-ups stay coherent
- [ ] All functional requirements demonstrable live
- [ ] README ready for submission

---



## Build order (summary)

```
Phase 1  KB + Pinecone ingest
    ↓
Phase 2  Supabase messages table (write + read history)
    ↓
Phase 3  FastAPI /chat (load memory → classify → RAG → answer/escalate → save)
    ↓
Phase 4  React chat UI (thread + conversation_id) + README
```

---



## Explicitly out of scope (all phases)

- User accounts / login  
- Human agent console  
- Ticket CRM / queues / notifications  
- WebSockets / multi-agent systems  
- Complex long-term memory / summarization pipelines (last N turns is enough)  
- Extra services beyond FastAPI, React+Vite, Supabase, Pinecone

---



## Suggested response contract (shared by Phase 3 + 4)


| Field               | Meaning                                    |
| ------------------- | ------------------------------------------ |
| `conversation_id`   | Session key for chat history / memory      |
| `category`          | billing / technical / account_access       |
| `confidence`        | 0–1 score used for the gate                |
| `action`            | `answer` or `escalate`                     |
| `answer`            | Grounded reply (null/empty if escalate)    |
| `sources`           | KB file / chunk ids                        |
| `escalation_reason` | Visible reason when `action` is `escalate` |


---



## Progress tracker


| Phase                               | Status                                                |
| ----------------------------------- | ----------------------------------------------------- |
| 1 — KB + Pinecone                   | Done (33 chunks + smoke-test)                         |
| 2 — Supabase conversations + memory | Done (messages table + write/read smoke-test)         |
| 3 — FastAPI core loop + history     | Done (`POST /chat` + smoke-test)                      |
| 4 — React UI + README               | Done (CloudDesk chat UI + root README)                |



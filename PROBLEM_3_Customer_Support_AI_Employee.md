# PROBLEM 3 — Customer Support AI Employee (Tier-1 Triage)

**Supervity — Forward Deployed Engineer Technical Screening Assessment**  
**Scope:** This assessment focuses **only** on Problem 3.  
**Timeline:** 24 hours from receiving the brief.

---

## 1. Scenario

Build a support chatbot for a **fictional SaaS product** that:

1. Classifies incoming tickets into categories (**billing**, **technical**, **account access**)
2. Answers FAQs using a **small provided knowledge base**
3. Escalates to a human when confidence is low

---

## 2. Functional Requirements (Must Deliver)

| # | Requirement | Notes |
|---|-------------|--------|
| 1 | **Classify** incoming messages into **at least three** ticket categories | Minimum: billing, technical, account access (you may add more if useful) |
| 2 | **Answer FAQs** using retrieval over a knowledge base (**RAG**) | Answers must be grounded in retrieved documents, not free hallucination |
| 3 | **Detect low-confidence or out-of-scope** queries and **escalate** with a **visible reason** | Escalation rationale must be shown to the user |
| 4 | Provide a **simple chat UI** for end-to-end interaction | User can send messages and see classification, answers, and escalations |

---

## 3. What Supervity Is Evaluating

| Criteria | What “good” looks like |
|----------|------------------------|
| **Groundedness** | Answers cite / stick to the provided knowledge-base documents |
| **Escalation quality** | Clear logic for when to escalate + a stated, visible rationale |
| **Conversational usability** | Chat feels usable end-to-end (clear categories, answers, escalations) |

---

## 4. Ground Rules (Apply to This Build)

- Use **any** language, framework, or AI/LLM provider you are comfortable with
- **AI coding assistants are allowed** — be ready to explain any part of your own code in a follow-up
- **Mock / synthetic data only** — no real customer data
- **Partial or scoped-down solutions are fine** if core reasoning is demonstrated and clearly explained
- If anything is **ambiguous**, **state the assumption you made** rather than asking — judgment under ambiguity is part of the evaluation
- Supervity will **clarify scope** if asked, but will **not** provide implementation guidance

---

## 5. Deliverables & Submission Checklist

You must submit:

- [ ] Link to a **public or shared code repository**
- [ ] **5-minute demo video** (see structure below)
- [ ] A short **README** covering setup instructions and **any assumptions made**
- [ ] Submission **within 24 hours** of receiving this brief (via the form/email shared with the brief)

### Demo video structure (5 minutes)

| Segment | Time | Content |
|---------|------|---------|
| Tech stack & architecture | ≈ 2 min | What you used and **why** |
| Live demonstration | ≈ 2 min | Working chat: classify → RAG answer → escalate with reason |
| One design tradeoff | ≈ 1 min | A tradeoff you made and **why** |

---

## 6. Problem-3 Success Criteria (Build Checklist)

Use this while implementing so nothing is missed:

### Classification
- [ ] Incoming message is labeled into **≥ 3 categories** (billing / technical / account access at minimum)
- [ ] Category is visible in the UI (or response metadata)

### RAG / FAQ answering
- [ ] Small knowledge base exists (docs, markdown, JSON, etc.)
- [ ] Retrieval step runs before answering (embeddings / keyword / hybrid — your choice)
- [ ] Answer is **grounded** in retrieved chunks (cite source snippets or doc IDs where possible)
- [ ] Do **not** invent product policies outside the KB

### Escalation
- [ ] Low-confidence answers trigger escalation
- [ ] Out-of-scope queries trigger escalation
- [ ] Escalation shows a **visible reason** (e.g. “No relevant KB match”, “Confidence 0.31 < threshold 0.55”)
- [ ] Escalation path is easy to spot in the chat UI

### Chat UI
- [ ] User can send a message and get a response in one flow
- [ ] Shows: category (+ optional confidence), answer or escalation, and rationale/sources
- [ ] Multi-turn conversation works at a basic level (optional but improves usability)

---

## 7. Suggested Architecture (Non-Binding)

You may deviate; document assumptions in the README.

```
User message
    │
    ▼
┌─────────────────┐
│  Classifier     │  → category: billing | technical | account_access | (other)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Retriever      │  → top-k chunks from knowledge base
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Confidence     │  → score / rules (similarity, LLM self-check, heuristics)
│  Gate           │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
 high       low / OOS
    │         │
    ▼         ▼
 Answer      Escalate
(grounded)   (visible reason)
```

### Suggested response shape (for UI clarity)

```json
{
  "category": "billing",
  "confidence": 0.82,
  "action": "answer | escalate",
  "answer": "...",
  "sources": ["kb/billing.md#refunds"],
  "escalation_reason": null
}
```

---

## 8. Assumptions You Should Explicitly Document

State these in the README (examples — replace with your real choices):

1. **Product name / domain** of the fictional SaaS (e.g. “Acme Cloud”)
2. **Exact category list** and how classification is done (LLM vs rules vs hybrid)
3. **KB format** and retrieval method (vector DB, BM25, simple embeddings, etc.)
4. **Confidence threshold** and how confidence is computed
5. **What counts as out-of-scope** (legal, competitor, unrelated topics, etc.)
6. **Escalation behavior** (message only vs ticket ID vs mock queue)
7. Any **scoped-down** parts (e.g. single-user chat, no auth, in-memory store)

---

## 9. Knowledge Base Expectation

The brief says “using a **small provided knowledge base**.” For this repo:

- Include a **small KB** you create for the fictional SaaS (FAQ docs covering billing, technical, account access)
- Keep it **small and inspectable** (a few markdown/JSON files is enough)
- RAG answers must be **traceable** to those files

If the employer later shares an official KB, swap yours for theirs without changing the pipeline.

---

## 10. Out of Scope (Unless You Choose to Stretch)

Not required by Problem 3:

- Real CRM / Zendesk / Intercom integration
- Multi-tenant auth or production deployment hardening
- Human agent console beyond showing an escalation reason
- Fine-tuning a custom model (prompting + RAG is enough)

---

## 11. Recommended Demo Script (Live Walkthrough)

Show these three paths live in the video:

1. **Happy path FAQ** — e.g. “How do I reset my password?” → category `account access` → grounded answer + sources  
2. **Category clarity** — e.g. billing question → classified as `billing` with a KB-grounded reply  
3. **Escalation** — e.g. out-of-scope or vague legal/compliance ask → escalate with a **visible reason**

Then briefly name **one tradeoff** (example: keyword retrieval vs embeddings for a tiny KB).

---

## 12. README Requirements (Submission)

Your repo README must include:

1. Setup / run instructions
2. Tech stack summary
3. Assumptions made
4. How classification works
5. How RAG / grounding works
6. How escalation confidence logic works
7. Link or note for the demo video (if not submitted separately)

---

## 13. Contact

Questions about **scope** only: reach out to the Supervity Talent team at the email this brief was sent from.  
They will **not** provide implementation guidance.

---

## Quick Reference — Problem 3 Only

| Item | Detail |
|------|--------|
| **Problem** | Customer Support AI Employee (Tier-1 Triage) |
| **Core loop** | Classify → Retrieve → Answer or Escalate |
| **Categories** | ≥ 3 (billing, technical, account access) |
| **RAG** | Required over a small KB |
| **Escalation** | Low confidence / OOS + visible reason |
| **UI** | Simple chat, end-to-end |
| **Eval** | Groundedness, escalation quality, usability |
| **Ship** | Repo + 5-min demo + README + assumptions |
| **Deadline** | 24 hours |

"""FastAPI entrypoint: exposes /health and POST /chat for the Supervity support UI."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .schemas import ChatRequest, ChatResponse
from .services.chat import handle_chat

app = FastAPI(
    title="Supervity Support AI Employee",
    description="Tier-1 triage chatbot: classify → RAG → answer or escalate",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    try:
        result = handle_chat(payload.message, payload.conversation_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 — surface clean API errors
        raise HTTPException(status_code=500, detail=f"Chat failed: {exc}") from exc

    return ChatResponse(
        conversation_id=result.conversation_id,
        category=result.category,
        confidence=result.confidence,
        action=result.action,
        answer=result.answer,
        sources=result.sources,
        escalation_reason=result.escalation_reason,
    )

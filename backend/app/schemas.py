"""Pydantic request/response models for the /chat API contract."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="User support message")
    conversation_id: str | None = Field(
        default=None,
        description="Optional existing conversation id for multi-turn memory",
    )


class ChatResponse(BaseModel):
    conversation_id: str
    category: str
    confidence: float
    action: Literal["answer", "escalate"]
    answer: str | None = None
    sources: list[str] = Field(default_factory=list)
    escalation_reason: str | None = None

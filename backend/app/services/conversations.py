"""Reads/writes chat turns in Supabase so the bot keeps conversation memory."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from ..config import Settings, get_settings
from .supabase_client import get_supabase_client, get_supabase_client_with_settings

Role = Literal["user", "assistant"]
Action = Literal["answer", "escalate"]


@dataclass(frozen=True)
class ChatMessage:
    id: str
    conversation_id: str
    role: str
    content: str
    category: str | None
    action: str | None
    confidence: float | None
    escalation_reason: str | None
    sources: list[Any]
    created_at: str


def _row_to_message(row: dict[str, Any]) -> ChatMessage:
    sources = row.get("sources") or []
    if not isinstance(sources, list):
        sources = []
    return ChatMessage(
        id=str(row["id"]),
        conversation_id=str(row["conversation_id"]),
        role=str(row["role"]),
        content=str(row.get("content") or ""),
        category=row.get("category"),
        action=row.get("action"),
        confidence=row.get("confidence"),
        escalation_reason=row.get("escalation_reason"),
        sources=sources,
        created_at=str(row.get("created_at") or ""),
    )


def save_message(
    *,
    conversation_id: str,
    role: Role,
    content: str,
    category: str | None = None,
    action: Action | None = None,
    confidence: float | None = None,
    escalation_reason: str | None = None,
    sources: list[Any] | None = None,
    settings: Settings | None = None,
) -> ChatMessage:
    """Insert one chat turn into Supabase messages."""
    settings = settings or get_settings()
    client = get_supabase_client_with_settings(settings)

    payload = {
        "conversation_id": conversation_id,
        "role": role,
        "content": content,
        "category": category,
        "action": action,
        "confidence": confidence,
        "escalation_reason": escalation_reason,
        "sources": sources or [],
    }
    response = client.table("messages").insert(payload).execute()
    if not response.data:
        raise RuntimeError("Failed to insert message into Supabase")
    return _row_to_message(response.data[0])


def save_turn(
    *,
    conversation_id: str,
    user_content: str,
    assistant_content: str,
    category: str | None = None,
    action: Action | None = None,
    confidence: float | None = None,
    escalation_reason: str | None = None,
    sources: list[Any] | None = None,
    settings: Settings | None = None,
) -> tuple[ChatMessage, ChatMessage]:
    """Write user + assistant messages for one chat turn."""
    settings = settings or get_settings()

    user_msg = save_message(
        conversation_id=conversation_id,
        role="user",
        content=user_content,
        settings=settings,
    )
    assistant_msg = save_message(
        conversation_id=conversation_id,
        role="assistant",
        content=assistant_content,
        category=category,
        action=action,
        confidence=confidence,
        escalation_reason=escalation_reason,
        sources=sources,
        settings=settings,
    )
    return user_msg, assistant_msg


def get_conversation_history(
    conversation_id: str,
    *,
    limit: int | None = None,
    settings: Settings | None = None,
) -> list[ChatMessage]:
    """
    Fetch last N messages for a conversation (oldest → newest).
    Used as conversation memory for follow-up answers.
    """
    settings = settings or get_settings()
    client = get_supabase_client_with_settings(settings)
    n = limit if limit is not None else settings.chat_history_limit

    response = (
        client.table("messages")
        .select("*")
        .eq("conversation_id", conversation_id)
        .order("created_at", desc=True)
        .limit(n)
        .execute()
    )
    rows = response.data or []
    messages = [_row_to_message(row) for row in rows]
    messages.reverse()  # chronological order for the LLM
    return messages


def history_as_chat_pairs(messages: list[ChatMessage]) -> list[dict[str, str]]:
    """Convert stored messages into simple {role, content} dicts for prompts."""
    return [{"role": m.role, "content": m.content} for m in messages]

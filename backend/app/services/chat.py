"""Orchestrates one chat turn: memory → classify → retrieve → answer/redirect → save."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from typing import Any, Literal

from ..config import Settings, get_settings
from .answer import (
    SCOPE_REDIRECT_REPLY,
    clean_user_facing_text,
    generate_fallback_reply,
    generate_forced_answer,
    generate_grounded_answer,
    generate_small_talk_reply,
)
from .classify import classify_message
from .conversations import ChatMessage, get_conversation_history, save_turn
from .pinecone_store import RetrievedChunk, query_similar

Action = Literal["answer", "escalate"]

_SUPPORT_CATEGORIES = {"billing", "technical", "account_access"}

_SMALL_TALK_RE = re.compile(
    r"^\s*("
    r"hi|hello|hey|hiya|yo|howdy|"
    r"good\s*(morning|afternoon|evening)|"
    r"how\s+are\s+you(?:\s+doing)?|what'?s\s+up|sup|how'?s\s+it\s+going|"
    r"i'?m\s+(fine|good|well|okay|ok)|im\s+(fine|good|well|okay|ok)|"
    r"fine(?:\s+thank(?:s|\s+you))?|all\s+good|doing\s+(fine|well|good)|"
    r"thanks(?:\s+a\s+lot)?|thank\s*you(?:\s+so\s+much)?|thx|ty|appreciate\s+it|"
    r"ok(?:ay)?|cool|great|nice|perfect|got\s+it|sounds\s+good|sure|"
    r"bye|goodbye|see\s+you|take\s+care|have\s+a\s+(good|nice)\s+day"
    r")[\s!.?,]*$",
    re.IGNORECASE,
)


@dataclass
class ChatResult:
    conversation_id: str
    category: str
    confidence: float
    action: Action
    answer: str | None
    sources: list[str]
    escalation_reason: str | None


def handle_chat(
    message: str,
    conversation_id: str | None = None,
    *,
    settings: Settings | None = None,
) -> ChatResult:
    # Avoid stale env/settings after .env edits during reload
    get_settings.cache_clear()
    settings = settings or get_settings()
    cleaned = (message or "").strip()
    if not cleaned:
        raise ValueError("message must not be empty")

    conversation_id = (conversation_id or "").strip() or str(uuid.uuid4())

    history = get_conversation_history(
        conversation_id,
        limit=settings.chat_history_limit,
        settings=settings,
    )

    if _is_small_talk(cleaned):
        reply = generate_small_talk_reply(
            settings,
            message=cleaned,
            history=history,
        )
        return _persist_and_return(
            settings=settings,
            conversation_id=conversation_id,
            user_content=cleaned,
            category="other",
            confidence=1.0,
            action="answer",
            answer=reply,
            sources=[],
            escalation_reason=None,
        )

    category = classify_message(settings, cleaned)
    # Only inherit prior category for short follow-ups ("how long is that link?").
    # Never overwrite clear out-of-scope asks (politics, poems, etc.).
    if category == "other" and history and _is_likely_follow_up(cleaned):
        prior = _last_support_category(history)
        if prior:
            category = prior

    chunks = _retrieve_chunks(settings, cleaned, history)
    confidence = float(chunks[0].score) if chunks else 0.0

    action, answer, reason, reply_sources = _decide(
        settings=settings,
        message=cleaned,
        category=category,
        confidence=confidence,
        chunks=chunks,
        history=history,
    )

    return _persist_and_return(
        settings=settings,
        conversation_id=conversation_id,
        user_content=cleaned,
        category=category,
        confidence=confidence,
        action=action,
        answer=answer,
        sources=reply_sources,
        escalation_reason=reason,
    )


def _retrieve_chunks(
    settings: Settings,
    message: str,
    history: list[ChatMessage],
) -> list[RetrievedChunk]:
    raw = query_similar(settings, message, top_k=settings.rag_top_k)
    if not history:
        return raw

    contextual = query_similar(
        settings,
        _build_retrieval_query(message, history),
        top_k=settings.rag_top_k,
    )
    if not raw:
        return contextual
    if not contextual:
        return raw
    # Keep whichever retrieval scored higher
    return contextual if contextual[0].score > raw[0].score else raw


def _persist_and_return(
    *,
    settings: Settings,
    conversation_id: str,
    user_content: str,
    category: str,
    confidence: float,
    action: Action,
    answer: str | None,
    sources: list[str],
    escalation_reason: str | None,
) -> ChatResult:
    assistant_content = clean_user_facing_text(answer or "")
    save_turn(
        conversation_id=conversation_id,
        user_content=user_content,
        assistant_content=assistant_content,
        category=category,
        action=action,
        confidence=confidence,
        escalation_reason=escalation_reason,
        sources=sources,
        settings=settings,
    )
    return ChatResult(
        conversation_id=conversation_id,
        category=category,
        confidence=round(confidence, 4),
        action=action,
        answer=assistant_content or None,
        sources=sources,
        escalation_reason=escalation_reason,
    )


def _last_support_category(history: list[ChatMessage]) -> str | None:
    for msg in reversed(history):
        if msg.role == "assistant" and msg.category in _SUPPORT_CATEGORIES:
            return msg.category
    return None


def _is_small_talk(message: str) -> bool:
    if len(message) > 80:
        return False
    return bool(_SMALL_TALK_RE.match(message))


_FOLLOW_UP_RE = re.compile(
    r"\b("
    r"that|this|it|those|these|the\s+link|how\s+long|what\s+about|"
    r"and\s+(for|about)|also|same|above|previous"
    r")\b",
    re.IGNORECASE,
)

_CLEARLY_OUT_OF_SCOPE_RE = re.compile(
    r"\b("
    r"prime\s*minister|president|poem|poetry|weather|cricket|football|"
    r"girlfriend|boyfriend|homework|recipe|joke|who\s+is|write\s+(me\s+)?a|"
    r"capital\s+of|movie|celebrity|sports"
    r")\b",
    re.IGNORECASE,
)


def _is_likely_follow_up(message: str) -> bool:
    """True only for short contextual follow-ups, not trivia/off-topic asks."""
    text = (message or "").strip()
    if len(text) > 120:
        return False
    if _CLEARLY_OUT_OF_SCOPE_RE.search(text):
        return False
    return bool(_FOLLOW_UP_RE.search(text))


def _decide(
    *,
    settings: Settings,
    message: str,
    category: str,
    confidence: float,
    chunks: list[RetrievedChunk],
    history: list[ChatMessage],
) -> tuple[Action, str | None, str | None, list[str]]:
    if category == "other":
        return (
            "escalate",
            SCOPE_REDIRECT_REPLY,
            "Outside primary support categories",
            [],
        )

    if not chunks:
        reply = generate_fallback_reply(
            settings,
            message=message,
            history=history,
            reason="No matching knowledge-base content",
        )
        return ("answer", reply, "No matching knowledge-base content", [])

    answer_chunks = _select_chunks_for_answer(category, chunks)

    # KEY FIX: if we retrieved chunks for an in-scope question, ALWAYS answer.
    # Pinecone scores can look "low" even when the right FAQ chunk is #1.
    generated = generate_grounded_answer(
        settings,
        message=message,
        history=history,
        chunks=answer_chunks,
    )

    if _should_escalate_from_model(generated):
        generated = generate_forced_answer(
            settings,
            message=message,
            history=history,
            chunks=answer_chunks,
        )

    if _should_escalate_from_model(generated) or not generated:
        reply = generate_fallback_reply(
            settings,
            message=message,
            history=history,
            reason="Could not form grounded answer",
        )
        return ("answer", reply, "Could not form grounded answer", [])

    return (
        "answer",
        clean_user_facing_text(generated),
        None,
        _source_labels(answer_chunks),
    )


def _select_chunks_for_answer(
    category: str,
    chunks: list[RetrievedChunk],
) -> list[RetrievedChunk]:
    matched = [c for c in chunks if c.category == category]
    return matched if matched else list(chunks)


def _build_retrieval_query(message: str, history: list[Any]) -> str:
    if not history:
        return message
    recent = history[-2:]
    prior = " | ".join(f"{m.role}: {m.content[:120]}" for m in recent)
    return f"{message}\nContext: {prior}"


def _should_escalate_from_model(text: str) -> bool:
    cleaned = (text or "").strip()
    if not cleaned:
        return True
    upper = cleaned.upper()
    return upper == "ESCALATE" or upper.startswith("ESCALATE")


def _source_labels(chunks: list[RetrievedChunk]) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for chunk in chunks:
        slug = _slugify(chunk.heading)
        label = f"{chunk.source}#{slug}" if slug else chunk.source
        if label not in seen:
            seen.add(label)
            labels.append(label)
    return labels


def _slugify(value: str) -> str:
    text = (value or "").strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")

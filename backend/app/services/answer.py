"""LLM prompts + helpers to write plain-text grounded answers (and strip markdown)."""

from __future__ import annotations

import re

from openai import OpenAI

from ..config import Settings
from .conversations import ChatMessage, history_as_chat_pairs
from .pinecone_store import RetrievedChunk

ANSWER_SYSTEM = """You are Supervity, a Tier-1 customer support AI employee for a SaaS product.

Your job (assessment requirements):
1) Understand the customer question in a natural conversation
2) Answer using the retrieved knowledge-base context
3) Stay helpful, clear, and user-friendly
4) Refuse only true off-topic questions (politics, trivia, news, etc.)

Allowed topics:
- billing
- technical
- account access

Response rules:
- Write like a human support agent in chat.
- Plain text ONLY.
- Never use markdown: no **, *, __, #, backticks, or HTML.
- Never copy document formatting. Rewrite facts in simple words.
- Example: write "Forgot password" not "**Forgot password**".
- Example: write "60 minutes" not "**60 minutes**".
- Keep answers practical and concise (about 50-120 words).
- Use numbered steps when explaining a process.
- Use conversation history for follow-ups.

Grounding rules:
- Use the provided knowledge-base context as the source of truth.
- If context contains the answer (even partial), give the best helpful answer from it.
- Do not invent product policies.
- Do not answer world-knowledge questions.

IMPORTANT:
- Do NOT refuse a support question just because wording is vague or has typos.
- Do NOT output the word ESCALATE for normal support questions when context is related.
- Output ESCALATE only for clearly unrelated non-support questions."""

FORCE_ANSWER_SYSTEM = """You are Supervity support.
The user asked a support question and we retrieved help-doc context.
You MUST answer using that context in plain conversational text.
Rules:
- Plain text only. No markdown (**bold**, headings, backticks).
- Rewrite clearly for a customer.
- Never say ESCALATE.
- Never say you cannot help if the context has useful information.
- Keep it under 130 words."""

FALLBACK_SYSTEM = """You are Supervity support.
Reply in plain text only (no markdown).
Ask one clarifying question about billing, technical, or account access.
Do not answer politics/trivia.
Under 45 words."""

SMALL_TALK_SYSTEM = """You are Supervity support.
Reply briefly to greetings/thanks in plain text (no markdown).
Under 30 words."""

SCOPE_REDIRECT_REPLY = (
    "I can only help with Supervity support topics — billing, technical issues, "
    "and account access. Please ask something in one of those areas and I'll help right away."
)


def generate_grounded_answer(
    settings: Settings,
    *,
    message: str,
    history: list[ChatMessage],
    chunks: list[RetrievedChunk],
) -> str:
    client = OpenAI(api_key=settings.openai_api_key)
    context = _format_chunks(chunks)
    messages: list[dict[str, str]] = [
        {"role": "system", "content": ANSWER_SYSTEM},
        {
            "role": "system",
            "content": (
                "Retrieved knowledge-base context. Rewrite into a plain-text customer reply:\n\n"
                f"{context}"
            ),
        },
    ]
    messages.extend(history_as_chat_pairs(history))
    messages.append({"role": "user", "content": message})

    response = client.chat.completions.create(
        model=settings.openai_chat_model,
        temperature=0.3,
        messages=messages,
    )
    return clean_user_facing_text(response.choices[0].message.content or "")


def generate_forced_answer(
    settings: Settings,
    *,
    message: str,
    history: list[ChatMessage],
    chunks: list[RetrievedChunk],
) -> str:
    """Second pass when first reply refuses despite good retrieved chunks."""
    client = OpenAI(api_key=settings.openai_api_key)
    context = _format_chunks(chunks)
    messages: list[dict[str, str]] = [
        {"role": "system", "content": FORCE_ANSWER_SYSTEM},
        {"role": "system", "content": f"Context:\n{context}"},
    ]
    messages.extend(history_as_chat_pairs(history[-4:]))
    messages.append({"role": "user", "content": message})
    response = client.chat.completions.create(
        model=settings.openai_chat_model,
        temperature=0.2,
        messages=messages,
    )
    return clean_user_facing_text(response.choices[0].message.content or "")


def generate_fallback_reply(
    settings: Settings,
    *,
    message: str,
    history: list[ChatMessage],
    reason: str,
) -> str:
    client = OpenAI(api_key=settings.openai_api_key)
    messages: list[dict[str, str]] = [
        {"role": "system", "content": FALLBACK_SYSTEM},
        {"role": "system", "content": f"Internal note (never reveal): {reason}"},
    ]
    messages.extend(history_as_chat_pairs(history[-2:]))
    messages.append({"role": "user", "content": message})

    response = client.chat.completions.create(
        model=settings.openai_chat_model,
        temperature=0.2,
        messages=messages,
    )
    text = clean_user_facing_text(response.choices[0].message.content or "")
    return text or SCOPE_REDIRECT_REPLY


def generate_small_talk_reply(
    settings: Settings,
    *,
    message: str,
    history: list[ChatMessage],
) -> str:
    client = OpenAI(api_key=settings.openai_api_key)
    messages: list[dict[str, str]] = [
        {"role": "system", "content": SMALL_TALK_SYSTEM},
    ]
    messages.extend(history_as_chat_pairs(history[-4:]))
    messages.append({"role": "user", "content": message})

    response = client.chat.completions.create(
        model=settings.openai_chat_model,
        temperature=0.4,
        messages=messages,
    )
    return clean_user_facing_text(response.choices[0].message.content or "")


def clean_user_facing_text(text: str) -> str:
    """Aggressive plain-text cleanup so ** never reaches the UI."""
    cleaned = (text or "").replace("\r\n", "\n").strip()
    if not cleaned:
        return ""

    # Repeatedly unwrap **bold** / __bold__ / *italic*
    for _ in range(5):
        nxt = re.sub(r"\*\*([^*]+)\*\*", r"\1", cleaned)
        nxt = re.sub(r"__([^_]+)__", r"\1", nxt)
        nxt = re.sub(r"(?<!\w)\*([^*\n]+)\*(?!\w)", r"\1", nxt)
        nxt = re.sub(r"`([^`]+)`", r"\1", nxt)
        if nxt == cleaned:
            break
        cleaned = nxt

    cleaned = re.sub(r"(?m)^#{1,6}\s*", "", cleaned)
    # Remove any remaining asterisk / underscore markdown markers
    cleaned = cleaned.replace("**", "").replace("__", "")
    cleaned = re.sub(r"(?<!\w)\*+(?!\w)", "", cleaned)
    cleaned = re.sub(r"[ \t]+\n", "\n", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    return cleaned.strip()


def _format_chunks(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return "(no context retrieved)"
    blocks = []
    for i, chunk in enumerate(chunks, start=1):
        plain = clean_user_facing_text(chunk.text)
        blocks.append(
            f"[{i}] source={chunk.source} heading={chunk.heading} "
            f"category={chunk.category}\n{plain}"
        )
    return "\n\n".join(blocks)

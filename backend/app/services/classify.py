"""Classifies user messages into billing / technical / account_access / other."""

from __future__ import annotations

import json
import re
from typing import Literal

from openai import OpenAI

from ..config import Settings

Category = Literal["billing", "technical", "account_access", "other"]

VALID_CATEGORIES = {"billing", "technical", "account_access", "other"}

CLASSIFY_SYSTEM = """You classify Supervity product-support messages.

Labels:
- billing: plans, pricing, invoices, refunds, payments, seats, cancellation
- technical: outages, downtime, status, performance, API errors, integrations, sync, slow app
- account_access: password reset, 2FA, locked accounts, invites, SSO, sessions/login
- other: clearly unrelated (politics, trivia, news, celebrities, sports, homework, etc.)

Rules:
- Ignore typos/spelling mistakes and still classify intent.
- If it could reasonably be product support, prefer billing/technical/account_access over other.
- Only use other for clearly non-support topics.

Return ONLY JSON: {"category":"<one of the four>"}"""

_KEYWORD_RULES: list[tuple[re.Pattern[str], Category]] = [
    (
        re.compile(
            r"outage|downtime|status|performance|slow|api|429|500|integrat|sync|webhook|error",
            re.I,
        ),
        "technical",
    ),
    (
        re.compile(
            r"refund|invoice|billing|seat|plan|price|pricing|cancel|payment|subscription",
            re.I,
        ),
        "billing",
    ),
    (
        re.compile(
            r"password|2fa|two[\s-]?factor|lock(?:ed)?|invite|sso|login|sign[\s-]?in|reset",
            re.I,
        ),
        "account_access",
    ),
]


def classify_message(settings: Settings, message: str) -> Category:
    keyword_hit = _keyword_category(message)

    client = OpenAI(api_key=settings.openai_api_key)
    response = client.chat.completions.create(
        model=settings.openai_chat_model,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": CLASSIFY_SYSTEM},
            {"role": "user", "content": message},
        ],
    )
    raw = (response.choices[0].message.content or "").strip()
    try:
        data = json.loads(raw)
        category = str(data.get("category", "other")).strip().lower()
    except json.JSONDecodeError:
        category = _fallback_category(raw)

    if category not in VALID_CATEGORIES:
        category = "other"

    # Keyword rescue: typos/short asks often misclassified as other
    if category == "other" and keyword_hit:
        return keyword_hit
    return category  # type: ignore[return-value]


def _keyword_category(message: str) -> Category | None:
    for pattern, category in _KEYWORD_RULES:
        if pattern.search(message):
            return category
    return None


def _fallback_category(raw: str) -> str:
    match = re.search(
        r"billing|technical|account_access|other", raw.lower().replace("-", "_")
    )
    return match.group(0) if match else "other"

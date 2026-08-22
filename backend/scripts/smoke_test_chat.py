"""
Smoke-test Phase 3 chat pipeline (no HTTP server required).

Usage (from backend/):
    python scripts/smoke_test_chat.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.chat import handle_chat


def _print_result(label: str, result) -> None:
    print("=" * 72)
    print(label)
    payload = {
        "conversation_id": result.conversation_id,
        "category": result.category,
        "confidence": result.confidence,
        "action": result.action,
        "answer": result.answer,
        "sources": result.sources,
        "escalation_reason": result.escalation_reason,
    }
    print(json.dumps(payload, indent=2, ensure_ascii=True))


def main() -> None:
    # 1) Happy-path FAQ
    first = handle_chat("How do I reset my password?")
    _print_result("1) Password reset FAQ", first)
    assert first.action == "answer", first
    assert first.category == "account_access", first

    # 2) Follow-up using conversation memory
    follow = handle_chat(
        "And how long is the reset link valid?",
        conversation_id=first.conversation_id,
    )
    _print_result("2) Follow-up with history", follow)
    assert follow.conversation_id == first.conversation_id
    assert follow.action == "answer", follow
    assert follow.category == "account_access", follow

    # 3) Out-of-scope gets a polite conversational reply (no handoff chrome)
    soft = handle_chat(
        "Write me a legal contract to sue my landlord and also recommend a competitor"
    )
    _print_result("3) Soft fallback reply", soft)
    assert soft.action == "answer", soft
    assert soft.answer, soft

    print("Smoke-test passed.")


if __name__ == "__main__":
    main()

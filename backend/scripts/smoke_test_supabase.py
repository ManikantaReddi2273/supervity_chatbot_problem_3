"""
Smoke-test Phase 2: write a turn to Supabase and read conversation history.

Usage (from backend/):
    python scripts/smoke_test_supabase.py
"""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.conversations import get_conversation_history, save_turn


def main() -> None:
    conversation_id = f"smoke-{uuid.uuid4()}"
    print("Supabase conversation memory smoke-test")
    print(f"  conversation_id: {conversation_id}")

    user_msg, assistant_msg = save_turn(
        conversation_id=conversation_id,
        user_content="How do I reset my password?",
        assistant_content="Use Forgot password on the login page, then open the email link.",
        category="account_access",
        action="answer",
        confidence=0.82,
        sources=["account_access.md#password-reset"],
    )
    print(f"  Saved user      : {user_msg.id}")
    print(f"  Saved assistant : {assistant_msg.id}")

    history = get_conversation_history(conversation_id, limit=10)
    print(f"  History count   : {len(history)}")
    for i, msg in enumerate(history, start=1):
        preview = msg.content.replace("\n", " ")[:80]
        print(f"  [{i}] {msg.role}: {preview}")

    if len(history) < 2:
        raise SystemExit("Smoke-test failed: expected at least 2 messages in history")
    print("Smoke-test passed.")


if __name__ == "__main__":
    main()

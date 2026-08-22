"""
Smoke-test: query Pinecone with sample questions and print retrieved chunks.

Usage (from backend/):
    python scripts/smoke_test_query.py
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings
from app.services.pinecone_store import query_similar

SAMPLE_QUESTIONS = [
    "How do I reset my password?",
    "What is your refund policy?",
    "What does API error 429 mean?",
]


def main() -> None:
    settings = get_settings()
    print("Pinecone smoke-test")
    print(f"  Index     : {settings.pinecone_index_name}")
    print(f"  Namespace : {settings.pinecone_namespace or '(default)'}")
    print(f"  Embedding : {settings.openai_embedding_model} @ {settings.openai_embedding_dimensions}")
    print()

    for question in SAMPLE_QUESTIONS:
        print("=" * 72)
        print(f"Q: {question}")
        matches = query_similar(settings, question, top_k=3)
        if not matches:
            print("  No matches returned — check namespace / ingest.")
            continue
        for i, m in enumerate(matches, start=1):
            preview = (
                m.text.replace("\n", " ")
                .replace("→", "->")
                .replace("—", "-")
                .replace("–", "-")
                [:160]
            )
            print(
                f"  [{i}] score={m.score:.4f}  {m.source}  |  {m.heading}  |  {m.category}"
            )
            print(f"      {preview}...")
        print()


if __name__ == "__main__":
    main()

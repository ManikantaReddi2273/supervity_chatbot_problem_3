"""
One-time knowledge base injection into Pinecone.

Usage (from the backend/ folder):
    python scripts/ingest_kb.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Allow `python scripts/ingest_kb.py` to import `app.*`
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.ingest import ingest_knowledge_base


def main() -> None:
    print("Starting knowledge base ingest...")
    print("  load Markdown → hybrid chunk → OpenAI embed → Pinecone upsert")
    result = ingest_knowledge_base()
    print("Ingest complete.")
    print(f"  Documents : {result.documents}")
    print(f"  Chunks    : {result.chunks}")
    print(f"  Upserted  : {result.upserted}")
    print(f"  Sources   : {', '.join(result.sources)}")


if __name__ == "__main__":
    main()

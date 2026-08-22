"""Loads local knowledge_base/*.md FAQ files before chunking and Pinecone ingest."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


CATEGORY_BY_FILENAME = {
    "billing.md": "billing",
    "technical.md": "technical",
    "account_access.md": "account_access",
}


@dataclass(frozen=True)
class LoadedDocument:
    source: str
    category: str
    text: str
    path: Path


def load_markdown_documents(kb_dir: Path) -> list[LoadedDocument]:
    """Load local Markdown FAQ files (no LangChain loader)."""
    if not kb_dir.exists():
        raise FileNotFoundError(f"Knowledge base directory not found: {kb_dir}")

    docs: list[LoadedDocument] = []
    for path in sorted(kb_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            continue
        category = CATEGORY_BY_FILENAME.get(path.name, path.stem)
        docs.append(
            LoadedDocument(
                source=path.name,
                category=category,
                text=text,
                path=path,
            )
        )

    if not docs:
        raise ValueError(f"No .md files found in {kb_dir}")
    return docs

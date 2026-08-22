"""One-shot KB ingest pipeline: load markdown → chunk → embed → upsert to Pinecone."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

from ..config import Settings, get_settings
from .chunking import chunk_documents
from .embeddings import embed_texts
from .loader import load_markdown_documents
from .pinecone_store import upsert_chunks


@dataclass
class IngestResult:
    documents: int
    chunks: int
    upserted: int
    sources: list[str]


def ingest_knowledge_base(
    settings: Settings | None = None,
    kb_dir: Path | None = None,
) -> IngestResult:
    """
    Full document injection pipeline:
    load Markdown → hybrid chunk → OpenAI embed → Pinecone upsert.
    Call this from a script later (e.g. scripts/ingest_kb.py).
    """
    settings = settings or get_settings()
    directory = kb_dir or settings.knowledge_base_dir

    documents = load_markdown_documents(directory)
    chunks = chunk_documents(
        documents,
        max_section_chars=settings.max_section_chars,
        chunk_size=settings.recursive_chunk_size,
        chunk_overlap=settings.recursive_chunk_overlap,
    )
    vectors = embed_texts(settings, [c.text for c in chunks])
    upserted = upsert_chunks(settings, chunks, vectors)

    return IngestResult(
        documents=len(documents),
        chunks=len(chunks),
        upserted=upserted,
        sources=[d.source for d in documents],
    )


def ingest_knowledge_base_dict(**kwargs) -> dict:
    """JSON-friendly wrapper for scripts / debugging."""
    result = ingest_knowledge_base(**kwargs)
    return asdict(result)

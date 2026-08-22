"""Pinecone upsert/query helpers for FAQ vector RAG (store + retrieve chunks)."""

from __future__ import annotations

from dataclasses import dataclass

from pinecone import Pinecone

from ..config import Settings
from .chunking import Chunk
from .embeddings import embed_texts


@dataclass(frozen=True)
class RetrievedChunk:
    id: str
    score: float
    text: str
    source: str
    category: str
    heading: str


def get_index(settings: Settings):
    pc = Pinecone(api_key=settings.pinecone_api_key)
    if settings.pinecone_host:
        return pc.Index(host=settings.pinecone_host)
    return pc.Index(settings.pinecone_index_name)


def query_similar(
    settings: Settings,
    question: str,
    *,
    top_k: int = 3,
) -> list[RetrievedChunk]:
    """Embed a question with OpenAI and retrieve top-k chunks from Pinecone."""
    vector = embed_texts(settings, [question])[0]
    index = get_index(settings)
    namespace = settings.pinecone_namespace or None

    query_kwargs = {
        "vector": vector,
        "top_k": top_k,
        "include_metadata": True,
    }
    if namespace:
        query_kwargs["namespace"] = namespace

    result = index.query(**query_kwargs)
    matches = result.get("matches") if isinstance(result, dict) else result.matches

    retrieved: list[RetrievedChunk] = []
    for match in matches or []:
        meta = match.get("metadata") if isinstance(match, dict) else (match.metadata or {})
        match_id = match.get("id") if isinstance(match, dict) else match.id
        score = match.get("score") if isinstance(match, dict) else match.score
        retrieved.append(
            RetrievedChunk(
                id=str(match_id),
                score=float(score or 0.0),
                text=str(meta.get("text", "")),
                source=str(meta.get("source", "")),
                category=str(meta.get("category", "")),
                heading=str(meta.get("heading", "")),
            )
        )
    return retrieved


def upsert_chunks(
    settings: Settings,
    chunks: list[Chunk],
    vectors: list[list[float]],
) -> int:
    """Upsert OpenAI vectors + metadata into Pinecone."""
    if len(chunks) != len(vectors):
        raise ValueError("chunks and vectors length mismatch")

    index = get_index(settings)
    records = []
    for chunk, values in zip(chunks, vectors):
        if len(values) != settings.openai_embedding_dimensions:
            raise ValueError(
                f"Embedding dim {len(values)} != "
                f"{settings.openai_embedding_dimensions}. "
                "Check OPENAI_EMBEDDING_DIMENSIONS and Pinecone index dimensions."
            )
        records.append(
            {
                "id": chunk.id,
                "values": values,
                "metadata": {
                    "text": chunk.text,
                    "source": chunk.source,
                    "category": chunk.category,
                    "heading": chunk.heading,
                },
            }
        )

    namespace = settings.pinecone_namespace or None
    batch_size = 100
    total = 0
    for i in range(0, len(records), batch_size):
        batch = records[i : i + batch_size]
        if namespace:
            index.upsert(vectors=batch, namespace=namespace)
        else:
            index.upsert(vectors=batch)
        total += len(batch)

    return total

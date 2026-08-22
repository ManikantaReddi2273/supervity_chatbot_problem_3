"""Creates OpenAI embeddings used for Pinecone ingest and query-time RAG search."""

from __future__ import annotations

from openai import OpenAI

from ..config import Settings


def embed_texts(settings: Settings, texts: list[str]) -> list[list[float]]:
    """Create OpenAI embeddings (text-embedding-3-small @ configured dims)."""
    if not texts:
        return []

    client = OpenAI(api_key=settings.openai_api_key)
    vectors: list[list[float]] = []

    # Batch to stay under API limits
    batch_size = 64
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        response = client.embeddings.create(
            model=settings.openai_embedding_model,
            input=batch,
            dimensions=settings.openai_embedding_dimensions,
        )
        # API returns data possibly out of order — sort by index
        ordered = sorted(response.data, key=lambda item: item.index)
        vectors.extend([item.embedding for item in ordered])

    return vectors

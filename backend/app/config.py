"""Loads env settings (OpenAI, Pinecone, Supabase) used across the backend."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# backend/.env
_BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(_BACKEND_DIR / ".env")

# Repo root (knowledge_base lives here)
REPO_ROOT = _BACKEND_DIR.parent
DEFAULT_KB_DIR = REPO_ROOT / "knowledge_base"


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    openai_chat_model: str
    openai_embedding_model: str
    openai_embedding_dimensions: int
    pinecone_api_key: str
    pinecone_index_name: str
    pinecone_host: str
    pinecone_namespace: str
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    knowledge_base_dir: Path
    max_section_chars: int = 1200
    recursive_chunk_size: int = 1000
    recursive_chunk_overlap: int = 150
    chat_history_limit: int = 10
    rag_top_k: int = 3
    # Env default: 0.20 (see backend/.env). Fallback if unset:
    confidence_threshold: float = 0.20


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    pinecone_key = os.getenv("PINECONE_API_KEY", "").strip()
    supabase_url = os.getenv("SUPABASE_URL", "").strip()
    supabase_service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()

    if not openai_key:
        raise ValueError("OPENAI_API_KEY is missing in backend/.env")
    if not pinecone_key:
        raise ValueError("PINECONE_API_KEY is missing in backend/.env")
    if not supabase_url:
        raise ValueError("SUPABASE_URL is missing in backend/.env")
    if not supabase_service_key:
        raise ValueError("SUPABASE_SERVICE_ROLE_KEY is missing in backend/.env")

    return Settings(
        openai_api_key=openai_key,
        openai_chat_model=os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini").strip(),
        openai_embedding_model=os.getenv(
            "OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"
        ).strip(),
        openai_embedding_dimensions=int(
            os.getenv("OPENAI_EMBEDDING_DIMENSIONS", "1024")
        ),
        pinecone_api_key=pinecone_key,
        pinecone_index_name=os.getenv("PINECONE_INDEX_NAME", "supervitychatbot").strip(),
        pinecone_host=os.getenv("PINECONE_HOST", "").strip(),
        pinecone_namespace=os.getenv("PINECONE_NAMESPACE", "").strip(),
        supabase_url=supabase_url,
        supabase_anon_key=os.getenv("SUPABASE_ANON_KEY", "").strip(),
        supabase_service_role_key=supabase_service_key,
        knowledge_base_dir=Path(
            os.getenv("KNOWLEDGE_BASE_DIR", str(DEFAULT_KB_DIR))
        ).resolve(),
        chat_history_limit=int(os.getenv("CHAT_HISTORY_LIMIT", "10")),
        rag_top_k=int(os.getenv("RAG_TOP_K", "3")),
        confidence_threshold=float(os.getenv("CONFIDENCE_THRESHOLD", "0.20")),
    )

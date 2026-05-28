from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


SITE_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = SITE_DIR.parent


@dataclass(frozen=True)
class Settings:
    app_name: str = "AgroTech"
    secret_key: str = os.getenv("AGROTECH_SECRET_KEY", "agrotech-dev")
    data_dir: Path = PROJECT_DIR / "DREs"
    history_path: Path = SITE_DIR / "files" / "json" / "agrotech_history.json"
    chunk_size: int = int(os.getenv("AGROTECH_CHUNK_SIZE", "1200"))
    chunk_overlap: int = int(os.getenv("AGROTECH_CHUNK_OVERLAP", "180"))
    retrieval_k: int = int(os.getenv("AGROTECH_RETRIEVAL_K", "5"))
    embedding_dimensions: int = int(os.getenv("AGROTECH_EMBEDDING_DIMENSIONS", "384"))
    embedding_model: str = os.getenv("AGROTECH_EMBEDDING_MODEL", "BAAI/bge-m3")
    embedding_version: str = os.getenv("AGROTECH_EMBEDDING_VERSION", "v1")
    embedding_batch_size: int = int(os.getenv("AGROTECH_EMBEDDING_BATCH_SIZE", "8"))
    retrieval_strategy: str = os.getenv("AGROTECH_RETRIEVAL_STRATEGY", "hybrid")
    hybrid_vector_weight: float = float(os.getenv("AGROTECH_HYBRID_VECTOR_WEIGHT", "0.65"))
    hybrid_text_weight: float = float(os.getenv("AGROTECH_HYBRID_TEXT_WEIGHT", "0.35"))
    reranker_enabled: bool = os.getenv("AGROTECH_RERANKER_ENABLED", "0").lower() in {"1", "true", "yes"}
    reranker_top_k: int = int(os.getenv("AGROTECH_RERANKER_TOP_K", "20"))
    allow_hashing_fallback: bool = os.getenv("AGROTECH_ALLOW_HASHING_FALLBACK", "0").lower() in {"1", "true", "yes"}
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql://agrotech:agrotech@127.0.0.1:5432/agrotech",
    )
    database_connect_timeout: int = int(os.getenv("AGROTECH_DB_CONNECT_TIMEOUT", "1"))
    rag_backend: str = os.getenv("AGROTECH_RAG_BACKEND", "auto")
    llm_provider: str = os.getenv("AGROTECH_LLM_PROVIDER", "none")
    llm_model: str = os.getenv("AGROTECH_LLM_MODEL", "llama3.2:3b")
    ollama_url: str = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
    llm_timeout_seconds: int = int(os.getenv("AGROTECH_LLM_TIMEOUT_SECONDS", "30"))
    llm_num_predict: int = int(os.getenv("AGROTECH_LLM_NUM_PREDICT", "512"))
    response_depth: str = os.getenv("AGROTECH_RESPONSE_DEPTH", "analytical")


settings = Settings()

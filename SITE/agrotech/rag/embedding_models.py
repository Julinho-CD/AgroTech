from __future__ import annotations

from functools import lru_cache
from typing import Iterable

from agrotech.config import settings
from agrotech.rag.embeddings import hashing_embedding


BGE_M3_MODEL = "BAAI/bge-m3"
BGE_M3_DIMENSIONS = 1024
HASHING_MODEL = "hashing-embedding-384"


def normalize_model_name(model_name: str | None = None) -> str:
    model = (model_name or settings.embedding_model or BGE_M3_MODEL).strip()
    if model.lower() in {"bge-m3", "baai/bge-m3"}:
        return BGE_M3_MODEL
    if model.lower() in {"hash", "hashing", HASHING_MODEL}:
        return HASHING_MODEL
    return model


def embedding_dimension(model_name: str | None = None) -> int:
    model = normalize_model_name(model_name)
    if model == BGE_M3_MODEL:
        return BGE_M3_DIMENSIONS
    if model == HASHING_MODEL:
        return 384
    return settings.embedding_dimensions


def embed_texts(texts: Iterable[str], model_name: str | None = None) -> list[list[float]]:
    model = normalize_model_name(model_name)
    items = list(texts)
    if model == HASHING_MODEL:
        return [hashing_embedding(text, dimensions=384) for text in items]
    if model == BGE_M3_MODEL:
        return _embed_with_sentence_transformers(items)
    if settings.allow_hashing_fallback:
        return [hashing_embedding(text) for text in items]
    raise RuntimeError(f"Modelo de embedding nao suportado: {model}.")


def embed_query(text: str, model_name: str | None = None) -> list[float]:
    return embed_texts([text], model_name=model_name)[0]


@lru_cache(maxsize=2)
def _sentence_transformer(model_name: str):
    try:
        from sentence_transformers import SentenceTransformer  # type: ignore
    except Exception as exc:
        raise RuntimeError(
            "Instale sentence-transformers para gerar embeddings reais com bge-m3."
        ) from exc
    return SentenceTransformer(model_name)


def _embed_with_sentence_transformers(texts: list[str]) -> list[list[float]]:
    model = _sentence_transformer(BGE_M3_MODEL)
    vectors = model.encode(
        texts,
        batch_size=settings.embedding_batch_size,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return [list(map(float, vector)) for vector in vectors]

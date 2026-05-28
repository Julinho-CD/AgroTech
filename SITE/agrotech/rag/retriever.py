from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
import re
import unicodedata
from time import monotonic

from agrotech.config import settings
from agrotech.domain import Chunk
from agrotech.db.postgres import connect
from agrotech.db.repositories import list_chunk_candidates, search_chunks, search_chunks_text
from agrotech.ingestion.pipeline import load_financial_chunks
from agrotech.rag.embedding_models import HASHING_MODEL, embed_query
from agrotech.rag.embeddings import cosine_similarity, hashing_embedding, tokenize
from agrotech.rag.reranker import rerank_chunks


_PGVECTOR_DISABLED_UNTIL = 0.0
_PGVECTOR_RETRY_SECONDS = 60.0
_STOPWORDS = {
    "qual",
    "quais",
    "quanto",
    "sobre",
    "entre",
    "para",
    "pela",
    "pelo",
    "como",
    "com",
    "dos",
    "das",
    "que",
    "foi",
    "ano",
    "anos",
    "em",
    "da",
    "de",
    "do",
    "a",
    "o",
    "e",
}
_PHRASE_BONUSES = (
    "receita liquida",
    "receita operacional",
    "lucro liquido",
    "lucro bruto",
    "resultado financeiro",
    "resultado operacional",
    "despesas financeiras",
    "receitas financeiras",
    "custo dos bens",
    "custos dos bens",
    "margem liquida",
    "ebitda",
)


@lru_cache(maxsize=1)
def _indexed_chunks() -> tuple[tuple[Chunk, tuple[float, ...], set[str]], ...]:
    indexed = []
    for chunk in load_financial_chunks():
        indexed.append((chunk, tuple(hashing_embedding(chunk.text)), set(tokenize(chunk.text))))
    return tuple(indexed)


def clear_retriever_cache() -> None:
    _indexed_chunks.cache_clear()


def retrieve(
    question: str,
    *,
    company: str | None = None,
    year_start: int | None = None,
    year_end: int | None = None,
    document_types: list[str] | None = None,
    k: int | None = None,
) -> list[Chunk]:
    global _PGVECTOR_DISABLED_UNTIL
    backend = settings.rag_backend.lower()
    pgvector_can_try = backend == "pgvector" or monotonic() >= _PGVECTOR_DISABLED_UNTIL
    if backend in {"auto", "pgvector"} and pgvector_can_try:
        try:
            chunks = retrieve_pgvector(
                question,
                company=company,
                year_start=year_start,
                year_end=year_end,
                document_types=document_types,
                k=k,
            )
            if chunks or backend == "pgvector":
                return chunks
        except Exception:
            if backend == "pgvector":
                raise
            _PGVECTOR_DISABLED_UNTIL = monotonic() + _PGVECTOR_RETRY_SECONDS
    return retrieve_local(
        question,
        company=company,
        year_start=year_start,
        year_end=year_end,
        document_types=document_types,
        k=k,
    )


def retrieve_local(
    question: str,
    *,
    company: str | None = None,
    year_start: int | None = None,
    year_end: int | None = None,
    document_types: list[str] | None = None,
    k: int | None = None,
) -> list[Chunk]:
    query_vector = hashing_embedding(question)
    query_tokens = set(tokenize(question))
    limit = k or settings.retrieval_k
    scored: list[Chunk] = []

    for chunk, vector, chunk_tokens in _indexed_chunks():
        if company and chunk.company.lower() != company.lower():
            continue
        if year_start and chunk.year < year_start:
            continue
        if year_end and chunk.year > year_end:
            continue
        if document_types and chunk.document_type not in document_types:
            continue

        semantic = cosine_similarity(query_vector, list(vector))
        lexical = len(query_tokens & chunk_tokens) / max(len(query_tokens), 1)
        score = (0.75 * semantic) + (0.25 * lexical)
        if score > 0:
            scored.append(replace(chunk, score=score))

    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:limit]


def retrieve_pgvector(
    question: str,
    *,
    company: str | None = None,
    year_start: int | None = None,
    year_end: int | None = None,
    document_types: list[str] | None = None,
    k: int | None = None,
) -> list[Chunk]:
    query_vector = embed_query(question)
    limit = k or settings.retrieval_k
    broad_limit = max(limit * 12, 80)
    with connect() as conn:
        vector_rows = search_chunks(
            conn,
            query_vector,
            company=company,
            year_start=year_start,
            year_end=year_end,
            document_types=document_types,
            k=broad_limit,
        )
        if settings.retrieval_strategy == "hybrid":
            text_rows = search_chunks_text(
                conn,
                question,
                company=company,
                year_start=year_start,
                year_end=year_end,
                document_types=document_types,
                k=broad_limit,
            )
            ranked_rows = _merge_hybrid_rows(vector_rows, text_rows, limit)
        else:
            candidate_rows = list_chunk_candidates(
                conn,
                company=company,
                year_start=year_start,
                year_end=year_end,
                document_types=document_types,
                limit=1000,
            )
            ranked_rows = _rank_hybrid(question, vector_rows, candidate_rows, limit)

    chunks: list[Chunk] = []
    for row in ranked_rows:
        metadata = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
        chunks.append(
            Chunk(
                id=str(row["id"]),
                storage_id=int(row["id"]),
                document_id=str(row["document_id"]),
                title=str(row["title"]),
                company=str(row["company"]),
                year=int(row["year"]),
                document_type=str(row["document_type"]),
                page=int(row["page_number"] or 0),
                chunk_index=int(row["chunk_index"]),
                text=str(row["chunk_text"]),
                score=float(row["score"] or 0.0),
                vector_score=float(row.get("vector_score") or 0.0),
                text_score=float(row.get("text_score") or 0.0),
                section=str(row["section"]) if row.get("section") else None,
                subsection=_metadata_value(row, metadata, "subsection"),
                cpc_number=_metadata_value(row, metadata, "cpc_number"),
                cpc_item=_metadata_value(row, metadata, "cpc_item"),
                accounting_priority=_metadata_value(row, metadata, "accounting_priority"),
                topic=_metadata_value(row, metadata, "topic"),
                allowed_usage=_metadata_value(row, metadata, "allowed_usage"),
                source_scope=_metadata_value(row, metadata, "source_scope"),
                is_financial_fact_source=_metadata_bool(row, metadata, "is_financial_fact_source"),
                metadata=metadata,
            )
        )
    if settings.reranker_enabled:
        return rerank_chunks(question, chunks, top_k=limit)
    return chunks


def _metadata_value(row: dict[str, object], metadata: dict[str, object], key: str) -> str | None:
    value = row.get(key)
    if value is None:
        value = metadata.get(key)
    return str(value) if value is not None else None


def _metadata_bool(row: dict[str, object], metadata: dict[str, object], key: str) -> bool | None:
    value = row.get(key)
    if value is None:
        value = metadata.get(key)
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    return str(value).lower() in {"1", "true", "yes", "sim"}


def _merge_hybrid_rows(
    vector_rows: list[dict[str, object]],
    text_rows: list[dict[str, object]],
    limit: int,
) -> list[dict[str, object]]:
    merged: dict[int, dict[str, object]] = {}
    max_vector = max((float(row.get("vector_score") or row.get("score") or 0.0) for row in vector_rows), default=1.0)
    max_text = max((float(row.get("text_score") or row.get("score") or 0.0) for row in text_rows), default=1.0)

    for row in vector_rows:
        row_id = int(row["id"])
        item = merged.setdefault(row_id, dict(row))
        item["vector_score"] = float(row.get("vector_score") or row.get("score") or 0.0) / max(max_vector, 0.0001)
        item["text_score"] = float(item.get("text_score") or 0.0)

    for row in text_rows:
        row_id = int(row["id"])
        item = merged.setdefault(row_id, dict(row))
        item["text_score"] = float(row.get("text_score") or row.get("score") or 0.0) / max(max_text, 0.0001)
        item["vector_score"] = float(item.get("vector_score") or 0.0)

    ranked: list[tuple[float, dict[str, object]]] = []
    for row in merged.values():
        vector_score = float(row.get("vector_score") or 0.0)
        text_score = float(row.get("text_score") or 0.0)
        score = (settings.hybrid_vector_weight * vector_score) + (settings.hybrid_text_weight * text_score)
        row["score"] = score
        ranked.append((score, row))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [row for _, row in ranked[:limit]]


def _rank_hybrid(
    question: str,
    vector_rows: list[dict[str, object]],
    candidate_rows: list[dict[str, object]],
    limit: int,
) -> list[dict[str, object]]:
    vector_by_id = {int(row["id"]): row for row in vector_rows}
    merged = {int(row["id"]): dict(row) for row in candidate_rows}
    for row_id, row in vector_by_id.items():
        merged.setdefault(row_id, dict(row))
        merged[row_id]["score"] = row.get("score") or 0.0

    query_terms = _normalized_terms(question)
    query_text = _normalize(question)
    if not query_terms:
        return list(vector_rows)[:limit]

    ranked: list[tuple[float, dict[str, object]]] = []
    for row_id, row in merged.items():
        text = str(row.get("chunk_text") or "")
        text_normalized = _normalize(text)
        text_terms = set(_TERM_RE.findall(text_normalized))
        lexical = len(query_terms & text_terms) / max(len(query_terms), 1)
        phrase_bonus = _phrase_bonus(query_text, text_normalized)
        structure_bonus = _structure_bonus(query_text, text_normalized)
        vector_score = float(vector_by_id.get(row_id, {}).get("score") or 0.0)
        score = (0.35 * vector_score) + (0.35 * lexical) + (0.15 * phrase_bonus) + structure_bonus
        if score > 0:
            row["score"] = score
            ranked.append((score, row))

    ranked.sort(key=lambda item: item[0], reverse=True)
    return [row for _, row in ranked[:limit]]


_TERM_RE = re.compile(r"[a-z0-9]{3,}")


def _normalize(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text or "")
    without_accents = "".join(char for char in normalized if not unicodedata.combining(char))
    return without_accents.lower()


def _normalized_terms(text: str) -> set[str]:
    return {term for term in _TERM_RE.findall(_normalize(text)) if term not in _STOPWORDS}


def _phrase_bonus(query_text: str, chunk_text: str) -> float:
    bonuses = [phrase for phrase in _PHRASE_BONUSES if phrase in query_text and phrase in chunk_text]
    return min(1.0, len(bonuses) * 0.5)


def _structure_bonus(query_text: str, chunk_text: str) -> float:
    bonus = 0.0
    asks_accounting_line = any(phrase in query_text for phrase in _PHRASE_BONUSES)
    if asks_accounting_line and "demonstracao do resultado" in chunk_text:
        bonus += 0.22
    if asks_accounting_line and "codigo da conta" in chunk_text:
        bonus += 0.12
    if asks_accounting_line and "dfs consolidadas" in chunk_text:
        bonus += 0.03
    if asks_accounting_line and ("informacoes geograficas" in chunk_text or "por segmento" in chunk_text):
        bonus -= 0.18
    if asks_accounting_line and "produto preco mercado" in chunk_text:
        bonus -= 0.12
    return bonus

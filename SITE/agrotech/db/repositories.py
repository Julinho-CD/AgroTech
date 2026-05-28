from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable

from agrotech.accounting.models import DreLine
from agrotech.config import settings
from agrotech.domain import Chunk, DocumentMetadata
from agrotech.rag.embedding_models import HASHING_MODEL, normalize_model_name


EMBEDDING_MODEL = HASHING_MODEL


def vector_literal(vector: Iterable[float]) -> str:
    return "[" + ",".join(f"{value:.8f}" for value in vector) + "]"


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def upsert_company(conn: Any, name: str, sector: str = "Agronegocio") -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO companies (name, sector)
            VALUES (%s, %s)
            ON CONFLICT (name) DO UPDATE SET sector = EXCLUDED.sector
            RETURNING id
            """,
            (name, sector),
        )
        return int(cur.fetchone()[0])


def upsert_document(conn: Any, document: DocumentMetadata) -> int:
    company_id = upsert_company(conn, document.company)
    file_hash = file_sha256(document.path) if document.path.exists() else None
    is_financial_fact_source = (
        document.is_financial_fact_source
        if document.is_financial_fact_source is not None
        else document.document_type in {"financial_primary", "dre"}
    )
    document_metadata = document.metadata or {}
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO documents (
                company_id, title, document_type, year, source, file_path,
                file_hash, source_scope, allowed_usage, is_financial_fact_source,
                accounting_priority, cpc_number, cpc_title, topic, version,
                metadata, ingestion_status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, 'pending')
            ON CONFLICT (file_hash) WHERE file_hash IS NOT NULL
            DO UPDATE SET
                title = EXCLUDED.title,
                company_id = EXCLUDED.company_id,
                document_type = EXCLUDED.document_type,
                year = EXCLUDED.year,
                source = EXCLUDED.source,
                file_path = EXCLUDED.file_path,
                source_scope = EXCLUDED.source_scope,
                allowed_usage = EXCLUDED.allowed_usage,
                is_financial_fact_source = EXCLUDED.is_financial_fact_source,
                accounting_priority = EXCLUDED.accounting_priority,
                cpc_number = EXCLUDED.cpc_number,
                cpc_title = EXCLUDED.cpc_title,
                topic = EXCLUDED.topic,
                version = EXCLUDED.version,
                metadata = EXCLUDED.metadata
            RETURNING id
            """,
            (
                company_id,
                document.title,
                document.document_type,
                document.year,
                document.source or document.path.name,
                str(document.path),
                file_hash,
                document.source_scope,
                document.allowed_usage,
                is_financial_fact_source,
                document.accounting_priority,
                document.cpc_number,
                document.cpc_title,
                document.topic,
                document.version,
                json.dumps(document_metadata, ensure_ascii=False),
            ),
        )
        return int(cur.fetchone()[0])


def replace_document_chunks(
    conn: Any,
    document_id: int,
    chunks: list[Chunk],
    embeddings: list[list[float]],
    *,
    embedding_model: str = EMBEDDING_MODEL,
) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            DELETE FROM answer_sources
            WHERE chunk_id IN (
                SELECT id FROM document_chunks WHERE document_id = %s
            )
            """,
            (document_id,),
        )
        cur.execute("DELETE FROM document_chunks WHERE document_id = %s", (document_id,))
        for global_index, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            metadata = {
                "source_document_id": chunk.document_id,
                "company": chunk.company,
                "year": chunk.year,
                "document_type": chunk.document_type,
                "section": chunk.section,
                "subsection": chunk.subsection,
                "cpc_number": chunk.cpc_number,
                "cpc_item": chunk.cpc_item,
                "accounting_priority": chunk.accounting_priority,
                "topic": chunk.topic,
                "allowed_usage": chunk.allowed_usage,
                "source_scope": chunk.source_scope,
                "is_financial_fact_source": chunk.is_financial_fact_source,
            }
            metadata.update(chunk.metadata or {})
            cur.execute(
                """
                INSERT INTO document_chunks (
                    document_id, chunk_index, chunk_text, page_number,
                    section, token_count, metadata
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb)
                RETURNING id
                """,
                (
                    document_id,
                    global_index,
                    chunk.text,
                    chunk.page,
                    chunk.section,
                    len(chunk.text.split()),
                    json.dumps(metadata, ensure_ascii=False),
                ),
            )
            chunk_id = int(cur.fetchone()[0])
            cur.execute(
                """
                INSERT INTO chunk_embeddings (
                    chunk_id, document_id, embedding, embedding_model,
                    embedding_dimension, embedding_version
                )
                VALUES (%s, %s, %s::vector, %s, vector_dims(%s::vector), %s)
                ON CONFLICT (chunk_id, embedding_model, embedding_version)
                DO UPDATE SET
                    document_id = EXCLUDED.document_id,
                    embedding = EXCLUDED.embedding,
                    embedding_dimension = EXCLUDED.embedding_dimension,
                    created_at = now()
                """,
                (
                    chunk_id,
                    document_id,
                    vector_literal(embedding),
                    normalize_model_name(embedding_model),
                    vector_literal(embedding),
                    settings.embedding_version,
                ),
            )
        cur.execute(
            "UPDATE documents SET ingestion_status = 'completed' WHERE id = %s",
            (document_id,),
        )


def upsert_chunk_embeddings(
    conn: Any,
    rows: list[tuple[int, int, list[float]]],
    *,
    embedding_model: str,
    embedding_version: str = "v1",
) -> None:
    model = normalize_model_name(embedding_model)
    with conn.cursor() as cur:
        for chunk_id, document_id, embedding in rows:
            vector = vector_literal(embedding)
            cur.execute(
                """
                INSERT INTO chunk_embeddings (
                    chunk_id, document_id, embedding, embedding_model,
                    embedding_dimension, embedding_version
                )
                VALUES (%s, %s, %s::vector, %s, vector_dims(%s::vector), %s)
                ON CONFLICT (chunk_id, embedding_model, embedding_version)
                DO UPDATE SET
                    document_id = EXCLUDED.document_id,
                    embedding = EXCLUDED.embedding,
                    embedding_dimension = EXCLUDED.embedding_dimension,
                    created_at = now()
                """,
                (chunk_id, document_id, vector, model, vector, embedding_version),
            )


def iter_chunks_for_embedding(
    conn: Any,
    *,
    document_types: list[str] | None = None,
    missing_model: str | None = None,
    missing_version: str | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    params: list[Any] = []
    join_params: list[Any] = []
    filters = ["d.document_type <> 'evaluation_only'"]
    if document_types:
        placeholders = ", ".join(["%s"] * len(document_types))
        params.extend(document_types)
        filters.append(f"d.document_type IN ({placeholders})")
    join_existing = ""
    if missing_model:
        join_params.extend([normalize_model_name(missing_model), missing_version or settings.embedding_version])
        join_existing = """
            LEFT JOIN chunk_embeddings existing
              ON existing.chunk_id = dc.id
             AND existing.embedding_model = %s
             AND existing.embedding_version = %s
        """
        filters.append("existing.id IS NULL")
    sql_limit = "LIMIT %s" if limit else ""
    if limit:
        params.append(limit)

    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT dc.id AS chunk_id, dc.document_id, dc.chunk_text
            FROM document_chunks dc
            JOIN documents d ON d.id = dc.document_id
            {join_existing}
            WHERE {' AND '.join(filters)}
            ORDER BY dc.document_id, dc.chunk_index
            {sql_limit}
            """,
            [*join_params, *params],
        )
        columns = [column.name for column in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]


def replace_dre_lines(conn: Any, document_id: int, lines: list[DreLine]) -> None:
    with conn.cursor() as cur:
        cur.execute("DELETE FROM dre_lines WHERE document_id = %s", (document_id,))
        if not lines:
            return

        cur.execute("SELECT company_id FROM documents WHERE id = %s", (document_id,))
        row = cur.fetchone()
        if not row:
            return
        company_id = int(row[0])

        for line in lines:
            cur.execute(
                """
                INSERT INTO dre_lines (
                    document_id, company_id, account_code, account_description,
                    normalized_account, period_year, period_label, amount,
                    unit, basis, page_number
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (document_id, account_code, period_year, basis)
                DO UPDATE SET
                    account_description = EXCLUDED.account_description,
                    normalized_account = EXCLUDED.normalized_account,
                    period_label = EXCLUDED.period_label,
                    amount = EXCLUDED.amount,
                    unit = EXCLUDED.unit,
                    page_number = EXCLUDED.page_number
                """,
                (
                    document_id,
                    company_id,
                    line.account_code,
                    line.account_description,
                    line.normalized_account,
                    line.period_year,
                    line.period_label,
                    line.amount,
                    line.unit,
                    line.basis,
                    line.page_number,
                ),
            )


def fetch_dre_lines(
    conn: Any,
    *,
    company: str | None = None,
    companies: list[str] | None = None,
    document_id: int | None = None,
    year: int | None = None,
    year_start: int | None = None,
    year_end: int | None = None,
    normalized_accounts: list[str] | None = None,
    limit: int = 500,
) -> list[dict[str, Any]]:
    params: list[Any] = []
    filters: list[str] = ["dl.amount IS NOT NULL"]
    if company:
        params.append(company)
        filters.append("c.name = %s")
    if companies:
        placeholders = ", ".join(["%s"] * len(companies))
        params.extend(companies)
        filters.append(f"c.name IN ({placeholders})")
    if document_id:
        params.append(document_id)
        filters.append("d.id = %s")
    if year:
        params.append(year)
        filters.append("dl.period_year = %s")
    if year_start:
        params.append(year_start)
        filters.append("dl.period_year >= %s")
    if year_end:
        params.append(year_end)
        filters.append("dl.period_year <= %s")
    if normalized_accounts:
        placeholders = ", ".join(["%s"] * len(normalized_accounts))
        params.extend(normalized_accounts)
        filters.append(f"dl.normalized_account IN ({placeholders})")

    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT
                dl.id,
                d.id AS document_id,
                d.title,
                c.name AS company,
                d.year AS document_year,
                d.document_type,
                dl.account_code,
                dl.account_description,
                dl.normalized_account,
                dl.period_year,
                dl.period_label,
                dl.amount,
                dl.unit,
                dl.basis,
                dl.page_number
            FROM dre_lines dl
            JOIN documents d ON d.id = dl.document_id
            JOIN companies c ON c.id = dl.company_id
            WHERE {' AND '.join(filters)}
            ORDER BY c.name, dl.period_year DESC, dl.basis, dl.account_code
            LIMIT %s
            """,
            [*params, limit],
        )
        columns = [column.name for column in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]


def fetch_dashboard_dre_metrics(
    conn: Any,
    *,
    company: str | None = None,
    document_id: int | None = None,
    year_start: int | None = None,
    year_end: int | None = None,
) -> list[dict[str, Any]]:
    accounts = [
        "revenue_net",
        "net_income",
        "cost_goods_services",
        "operating_expenses",
        "selling_expenses",
        "administrative_expenses",
    ]
    return fetch_dre_lines(
        conn,
        company=company,
        document_id=document_id,
        year_start=year_start,
        year_end=year_end,
        normalized_accounts=accounts,
        limit=5000,
    )


def search_chunks(
    conn: Any,
    query_embedding: list[float],
    *,
    company: str | None = None,
    year: int | None = None,
    year_start: int | None = None,
    year_end: int | None = None,
    document_types: list[str] | None = None,
    k: int = 5,
    embedding_model: str | None = None,
    embedding_version: str | None = None,
) -> list[dict[str, Any]]:
    query_vector = vector_literal(query_embedding)
    model = normalize_model_name(embedding_model or settings.embedding_model)
    version = embedding_version or settings.embedding_version
    params: list[Any] = [model, version]
    filters = ["ce.embedding_model = %s", "ce.embedding_version = %s"]
    filters.append("d.document_type <> 'evaluation_only'")
    if company:
        params.append(company)
        filters.append("c.name = %s")
    if year:
        params.append(year)
        filters.append("d.year = %s")
    if year_start:
        params.append(year_start)
        filters.append("d.year >= %s")
    if year_end:
        params.append(year_end)
        filters.append("d.year <= %s")
    if document_types:
        placeholders = ", ".join(["%s"] * len(document_types))
        params.extend(document_types)
        filters.append(f"d.document_type IN ({placeholders})")

    with conn.cursor() as cur:
        cur.execute(
            f"""
            WITH candidates AS MATERIALIZED (
                SELECT
                    dc.id,
                    d.id AS document_id,
                    d.title,
                    c.name AS company,
                    d.year,
                    d.document_type,
                    d.source_scope,
                    d.allowed_usage,
                    d.is_financial_fact_source,
                    d.accounting_priority,
                    d.cpc_number,
                    d.cpc_title,
                    d.topic,
                    d.version,
                    dc.page_number,
                    dc.section,
                    dc.metadata,
                    dc.chunk_index,
                    dc.chunk_text,
                    ce.embedding,
                    ce.embedding_model,
                    ce.embedding_version,
                    ce.embedding_dimension
                FROM chunk_embeddings ce
                JOIN document_chunks dc ON dc.id = ce.chunk_id
                JOIN documents d ON d.id = dc.document_id
                JOIN companies c ON c.id = d.company_id
                WHERE {' AND '.join(filters)}
            )
            SELECT
                id,
                document_id,
                title,
                company,
                year,
                document_type,
                source_scope,
                allowed_usage,
                is_financial_fact_source,
                accounting_priority,
                cpc_number,
                cpc_title,
                topic,
                version,
                page_number,
                section,
                metadata,
                chunk_index,
                chunk_text,
                embedding_model,
                embedding_version,
                embedding_dimension,
                1 - (embedding <=> %s::vector) AS score,
                1 - (embedding <=> %s::vector) AS vector_score,
                0.0 AS text_score
            FROM candidates
            ORDER BY embedding <=> %s::vector
            LIMIT %s
            """,
            [*params, query_vector, query_vector, query_vector, k],
        )
        columns = [column.name for column in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]


def search_chunks_text(
    conn: Any,
    query: str,
    *,
    company: str | None = None,
    year: int | None = None,
    year_start: int | None = None,
    year_end: int | None = None,
    document_types: list[str] | None = None,
    k: int = 20,
) -> list[dict[str, Any]]:
    params: list[Any] = [query]
    filters = ["d.document_type <> 'evaluation_only'"]
    if company:
        params.append(company)
        filters.append("c.name = %s")
    if year:
        params.append(year)
        filters.append("d.year = %s")
    if year_start:
        params.append(year_start)
        filters.append("d.year >= %s")
    if year_end:
        params.append(year_end)
        filters.append("d.year <= %s")
    if document_types:
        placeholders = ", ".join(["%s"] * len(document_types))
        params.extend(document_types)
        filters.append(f"d.document_type IN ({placeholders})")

    with conn.cursor() as cur:
        cur.execute(
            f"""
            WITH query AS (
                SELECT websearch_to_tsquery('portuguese', %s) AS tsq
            )
            SELECT
                dc.id,
                d.id AS document_id,
                d.title,
                c.name AS company,
                d.year,
                d.document_type,
                d.source_scope,
                d.allowed_usage,
                d.is_financial_fact_source,
                d.accounting_priority,
                d.cpc_number,
                d.cpc_title,
                d.topic,
                d.version,
                dc.page_number,
                dc.section,
                dc.metadata,
                dc.chunk_index,
                dc.chunk_text,
                ts_rank_cd(dc.search_vector, query.tsq) AS score,
                0.0 AS vector_score,
                ts_rank_cd(dc.search_vector, query.tsq) AS text_score
            FROM document_chunks dc
            JOIN documents d ON d.id = dc.document_id
            JOIN companies c ON c.id = d.company_id
            CROSS JOIN query
            WHERE {' AND '.join(filters)}
              AND dc.search_vector @@ query.tsq
            ORDER BY ts_rank_cd(dc.search_vector, query.tsq) DESC
            LIMIT %s
            """,
            [*params, k],
        )
        columns = [column.name for column in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]


def list_chunk_candidates(
    conn: Any,
    *,
    company: str | None = None,
    year: int | None = None,
    year_start: int | None = None,
    year_end: int | None = None,
    document_types: list[str] | None = None,
    limit: int = 800,
) -> list[dict[str, Any]]:
    params: list[Any] = []
    filters = ["d.document_type <> 'evaluation_only'"]
    if company:
        params.append(company)
        filters.append("c.name = %s")
    if year:
        params.append(year)
        filters.append("d.year = %s")
    if year_start:
        params.append(year_start)
        filters.append("d.year >= %s")
    if year_end:
        params.append(year_end)
        filters.append("d.year <= %s")
    if document_types:
        placeholders = ", ".join(["%s"] * len(document_types))
        params.extend(document_types)
        filters.append(f"d.document_type IN ({placeholders})")

    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT
                dc.id,
                d.id AS document_id,
                d.title,
                c.name AS company,
                d.year,
                d.document_type,
                d.source_scope,
                d.allowed_usage,
                d.is_financial_fact_source,
                d.accounting_priority,
                d.cpc_number,
                d.cpc_title,
                d.topic,
                d.version,
                dc.page_number,
                dc.section,
                dc.metadata,
                dc.chunk_index,
                dc.chunk_text,
                0.0 AS score
            FROM document_chunks dc
            JOIN documents d ON d.id = dc.document_id
            JOIN companies c ON c.id = d.company_id
            WHERE {' AND '.join(filters)}
            ORDER BY d.year DESC, d.title, dc.page_number, dc.chunk_index
            LIMIT %s
            """,
            [*params, limit],
        )
        columns = [column.name for column in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]


def save_question_answer(
    conn: Any,
    *,
    user_key: str,
    question: str,
    answer: str,
    filters: dict[str, Any],
    metrics: dict[str, Any],
    sources: list[dict[str, Any]],
) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO questions (user_key, question, filters)
            VALUES (%s, %s, %s::jsonb)
            RETURNING id
            """,
            (user_key, question, json.dumps(filters, ensure_ascii=False)),
        )
        question_id = int(cur.fetchone()[0])
        cur.execute(
            """
            INSERT INTO answers (question_id, answer, metrics)
            VALUES (%s, %s, %s::jsonb)
            RETURNING id
            """,
            (question_id, answer, json.dumps(metrics, ensure_ascii=False)),
        )
        answer_id = int(cur.fetchone()[0])
        for source in sources:
            chunk_id = source.get("chunk_id")
            if not isinstance(chunk_id, int):
                continue
            cur.execute(
                """
                INSERT INTO answer_sources (answer_id, chunk_id, score)
                VALUES (%s, %s, %s)
                """,
                (answer_id, chunk_id, source.get("score")),
            )
        return answer_id


def save_feedback(
    conn: Any,
    *,
    answer_id: int,
    user_key: str,
    rating: str,
    comment: str | None = None,
) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO answer_feedback (answer_id, user_key, rating, comment)
            VALUES (%s, %s, %s, %s)
            RETURNING id
            """,
            (answer_id, user_key, rating, comment),
        )
        return int(cur.fetchone()[0])


def list_recent_interactions(conn: Any, limit: int = 50) -> list[dict[str, Any]]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                q.id AS question_id,
                a.id AS answer_id,
                q.created_at,
                q.user_key,
                q.question,
                a.answer,
                q.filters,
                a.metrics,
                COALESCE(
                    jsonb_agg(
                        jsonb_build_object(
                            'chunk_id', dc.id,
                            'document_title', d.title,
                            'company', c.name,
                            'year', d.year,
                            'document_type', d.document_type,
                            'page', dc.page_number,
                            'section', dc.section,
                            'score', ans.score,
                            'chunk_excerpt', left(regexp_replace(dc.chunk_text, '\\s+', ' ', 'g'), 480)
                        )
                    ) FILTER (WHERE dc.id IS NOT NULL),
                    '[]'::jsonb
                ) AS sources
            FROM questions q
            JOIN answers a ON a.question_id = q.id
            LEFT JOIN answer_sources ans ON ans.answer_id = a.id
            LEFT JOIN document_chunks dc ON dc.id = ans.chunk_id
            LEFT JOIN documents d ON d.id = dc.document_id
            LEFT JOIN companies c ON c.id = d.company_id
            GROUP BY q.id, a.id
            ORDER BY q.created_at DESC
            LIMIT %s
            """,
            (limit,),
        )
        columns = [column.name for column in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]


def list_document_catalog(conn: Any) -> list[dict[str, Any]]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                d.id,
                d.title,
                c.name AS company,
                d.year,
                d.document_type,
                d.source,
                d.file_path,
                d.source_scope,
                d.allowed_usage,
                d.is_financial_fact_source,
                d.accounting_priority,
                d.cpc_number,
                d.cpc_title,
                d.topic,
                d.version,
                d.metadata,
                d.ingestion_status,
                count(dc.id) AS chunks
            FROM documents d
            JOIN companies c ON c.id = d.company_id
            LEFT JOIN document_chunks dc ON dc.document_id = d.id
            GROUP BY d.id, c.name
            ORDER BY d.document_type, c.name, d.year, d.title
            """
        )
        columns = [column.name for column in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]


def get_document_file_path(conn: Any, document_id: int) -> str | None:
    with conn.cursor() as cur:
        cur.execute("SELECT file_path FROM documents WHERE id = %s", (document_id,))
        row = cur.fetchone()
        return str(row[0]) if row and row[0] else None

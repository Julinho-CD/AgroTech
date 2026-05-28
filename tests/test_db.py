import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from db_helpers import db_connection_or_skip


REQUIRED_TABLES = {
    "companies",
    "documents",
    "document_chunks",
    "chunk_embeddings",
    "questions",
    "answers",
    "answer_sources",
    "dre_lines",
}


def test_postgres_pgvector_schema_is_ready():
    manager, conn = db_connection_or_skip()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT extname FROM pg_extension WHERE extname = 'vector'")
            assert cur.fetchone() is not None

            cur.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                """
            )
            existing = {row[0] for row in cur.fetchall()}
            assert REQUIRED_TABLES <= existing
    finally:
        manager.__exit__(None, None, None)


def test_postgres_has_ingested_dres_and_embeddings():
    manager, conn = db_connection_or_skip()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT c.name, count(DISTINCT d.id), count(dc.id), count(ce.id)
                FROM companies c
                JOIN documents d ON d.company_id = c.id
                JOIN document_chunks dc ON dc.document_id = d.id
                JOIN chunk_embeddings ce ON ce.chunk_id = dc.id
                WHERE d.document_type = 'financial_primary'
                GROUP BY c.name
                """
            )
            rows = {row[0]: row[1:] for row in cur.fetchall()}

        assert {"Boa Safra", "BrasilAgro", "Pomifrutas", "SLC Agrícola"} <= set(rows)
        assert all(document_count > 0 for document_count, _, _ in rows.values())
        assert all(chunk_count > 0 for _, chunk_count, _ in rows.values())
        assert all(embedding_count > 0 for _, _, embedding_count in rows.values())
    finally:
        manager.__exit__(None, None, None)


def test_postgres_has_structured_dre_lines():
    manager, conn = db_connection_or_skip()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT count(*)
                FROM dre_lines
                WHERE normalized_account IN ('revenue_net', 'net_income')
                """
            )
            count = cur.fetchone()[0]
        assert count > 0
    finally:
        manager.__exit__(None, None, None)


def test_postgres_has_bge_m3_embeddings():
    manager, conn = db_connection_or_skip()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT count(*)
                FROM chunk_embeddings
                WHERE embedding_model = 'BAAI/bge-m3'
                  AND embedding_version = 'v1'
                  AND embedding_dimension = 1024
                """
            )
            bge_count = cur.fetchone()[0]
            cur.execute("SELECT count(*) FROM document_chunks")
            chunk_count = cur.fetchone()[0]
        assert bge_count == chunk_count
    finally:
        manager.__exit__(None, None, None)


def test_postgres_has_business_guides_ingested():
    manager, conn = db_connection_or_skip()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM documents WHERE document_type = 'business_guide'")
            assert cur.fetchone()[0] >= 6
    finally:
        manager.__exit__(None, None, None)

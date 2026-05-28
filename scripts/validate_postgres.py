from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "SITE"
sys.path.insert(0, str(SITE))

from agrotech.db.postgres import connect
from agrotech.db.repositories import replace_document_chunks, search_chunks, upsert_document
from agrotech.documents import list_documents
from agrotech.ingestion.chunker import build_chunks
from agrotech.ingestion.pdf_loader import load_pdf_pages
from agrotech.rag.embeddings import hashing_embedding


REQUIRED_TABLES = {
    "companies",
    "documents",
    "document_chunks",
    "chunk_embeddings",
    "questions",
    "answers",
    "answer_sources",
}


def apply_schema(conn) -> None:
    schema = SITE / "agrotech" / "db" / "schema.sql"
    with conn.cursor() as cur:
        cur.execute(schema.read_text(encoding="utf-8"))


def validate_schema(conn) -> None:
    with conn.cursor() as cur:
        cur.execute("SELECT extname FROM pg_extension WHERE extname = 'vector'")
        if cur.fetchone() is None:
            raise RuntimeError("Extensao pgvector nao esta habilitada.")

        cur.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
            """
        )
        existing = {row[0] for row in cur.fetchall()}
        missing = REQUIRED_TABLES - existing
        if missing:
            raise RuntimeError(f"Tabelas ausentes: {', '.join(sorted(missing))}")


def ingest_one_document_per_company(conn) -> None:
    selected = {}
    for document in list_documents():
        selected.setdefault(document.company, document)

    for document in selected.values():
        pages = load_pdf_pages(document.path)
        if not pages:
            raise RuntimeError(f"PDF sem texto extraido: {document.path}")
        chunks = build_chunks(document, pages)
        embeddings = [hashing_embedding(chunk.text) for chunk in chunks]
        document_id = upsert_document(conn, document)
        replace_document_chunks(conn, document_id, chunks, embeddings)
        print(f"Ingerido para validacao: {document.title} ({len(chunks)} chunks)")


def validate_search(conn) -> None:
    rows = search_chunks(
        conn,
        hashing_embedding("receita liquida BrasilAgro 2022"),
        company="BrasilAgro",
        k=5,
    )
    if not rows:
        raise RuntimeError("Busca pgvector nao retornou chunks para BrasilAgro.")
    if rows[0]["company"] != "BrasilAgro":
        raise RuntimeError("Busca pgvector retornou empresa incorreta.")
    print(
        "Busca pgvector OK: "
        f"{rows[0]['company']} {rows[0]['year']} p.{rows[0]['page_number']} "
        f"score={rows[0]['score']:.4f}"
    )


def main() -> None:
    try:
        with connect() as conn:
            apply_schema(conn)
            validate_schema(conn)
            ingest_one_document_per_company(conn)
            validate_search(conn)
            conn.commit()
        print("PostgreSQL local + pgvector validado com sucesso.")
    except Exception as exc:
        raise SystemExit(f"Falha na validacao PostgreSQL + pgvector: {exc}") from exc


if __name__ == "__main__":
    main()

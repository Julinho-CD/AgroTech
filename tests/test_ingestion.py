import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from agrotech.db.repositories import replace_document_chunks, upsert_document
from agrotech.documents import list_documents
from agrotech.domain import Chunk, DocumentMetadata
from agrotech.ingestion.chunker import build_chunks
from agrotech.ingestion.pdf_loader import load_pdf_pages
from agrotech.rag.embeddings import hashing_embedding

from db_helpers import db_connection_or_skip


def test_ingestion_builds_chunks_and_embeddings_from_real_pdf():
    document = next(doc for doc in list_documents() if doc.company == "Pomifrutas" and doc.year == 2021)
    pages = load_pdf_pages(document.path)

    chunks = build_chunks(document, pages[:2])
    embeddings = [hashing_embedding(chunk.text) for chunk in chunks]

    assert chunks
    assert len(chunks) == len(embeddings)
    assert all(chunk.company == "Pomifrutas" for chunk in chunks)
    assert all(chunk.year == 2021 for chunk in chunks)
    assert all(chunk.page in {1, 2} for chunk in chunks)
    assert all(chunk.text.strip() for chunk in chunks)
    assert all(len(embedding) == 384 for embedding in embeddings)


def test_ingestion_can_persist_chunks_and_embeddings_in_transaction(tmp_path):
    manager, conn = db_connection_or_skip()
    try:
        fake_pdf = tmp_path / "DRE TESTE 2099.pdf"
        fake_pdf.write_bytes(b"fake")
        document = DocumentMetadata(
            id="teste-2099",
            title="DRE Teste 2099",
            company="Empresa Teste",
            year=2099,
            document_type="financial_primary",
            path=fake_pdf,
            source=fake_pdf.name,
        )
        chunks = [
            Chunk(
                id="chunk-teste-1",
                document_id=document.id,
                title=document.title,
                company=document.company,
                year=document.year,
                document_type=document.document_type,
                page=1,
                chunk_index=0,
                text="Receita liquida teste 100 lucro liquido teste 10.",
            )
        ]
        embeddings = [hashing_embedding(chunks[0].text)]

        document_id = upsert_document(conn, document)
        replace_document_chunks(conn, document_id, chunks, embeddings)

        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM document_chunks WHERE document_id = %s", (document_id,))
            assert cur.fetchone()[0] == 1
            cur.execute(
                """
                SELECT count(*)
                FROM chunk_embeddings ce
                JOIN document_chunks dc ON dc.id = ce.chunk_id
                WHERE dc.document_id = %s
                """,
                (document_id,),
            )
            assert cur.fetchone()[0] == 1
    finally:
        conn.rollback()
        manager.__exit__(None, None, None)


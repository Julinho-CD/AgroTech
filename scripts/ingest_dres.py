from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "SITE"
sys.path.insert(0, str(SITE))

from agrotech.db.postgres import connect
from agrotech.db.repositories import replace_document_chunks, replace_dre_lines, upsert_document
from agrotech.documents import list_documents
from agrotech.ingestion.chunker import build_chunks
from agrotech.ingestion.dre_parser import parse_dre_lines
from agrotech.ingestion.pdf_loader import load_pdf_pages
from agrotech.rag.embeddings import hashing_embedding


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingere DREs no PostgreSQL + pgvector.")
    parser.add_argument("--company", help="Filtra por empresa, ex.: BrasilAgro")
    parser.add_argument("--year", type=int, help="Filtra por ano, ex.: 2022")
    args = parser.parse_args()

    documents = list_documents()
    if args.company:
        documents = [doc for doc in documents if doc.company.lower() == args.company.lower()]
    if args.year:
        documents = [doc for doc in documents if doc.year == args.year]

    if not documents:
        raise SystemExit("Nenhuma DRE encontrada para os filtros informados.")

    with connect() as conn:
        for document in documents:
            pages = load_pdf_pages(document.path)
            if not pages:
                print(f"[aviso] Sem texto extraido: {document.path}")
                continue
            chunks = build_chunks(document, pages)
            embeddings = [hashing_embedding(chunk.text) for chunk in chunks]
            dre_lines = parse_dre_lines(document, pages)
            document_id = upsert_document(conn, document)
            replace_document_chunks(conn, document_id, chunks, embeddings)
            replace_dre_lines(conn, document_id, dre_lines)
            print(f"Ingerido: {document.title} ({len(chunks)} chunks, {len(dre_lines)} linhas DRE)")
        conn.commit()


if __name__ == "__main__":
    main()

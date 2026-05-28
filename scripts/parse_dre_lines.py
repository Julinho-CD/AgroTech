from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "SITE"
sys.path.insert(0, str(SITE))

from agrotech.db.postgres import connect
from agrotech.db.repositories import replace_dre_lines, upsert_document
from agrotech.documents import list_documents
from agrotech.ingestion.dre_parser import parse_dre_lines
from agrotech.ingestion.pdf_loader import load_pdf_pages


def main() -> None:
    parser = argparse.ArgumentParser(description="Extrai linhas estruturadas das DREs ja catalogadas.")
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
            lines = parse_dre_lines(document, pages)
            document_id = upsert_document(conn, document)
            replace_dre_lines(conn, document_id, lines)
            print(f"Linhas DRE: {document.title} ({len(lines)} linhas)")
        conn.commit()


if __name__ == "__main__":
    main()


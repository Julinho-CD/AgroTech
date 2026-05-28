from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "SITE"
sys.path.insert(0, str(SITE))

from agrotech.rag.retriever import retrieve


def main() -> None:
    parser = argparse.ArgumentParser(description="Testa a busca usada pelo RAG.")
    parser.add_argument("question", nargs="?", default="receita liquida BrasilAgro 2022")
    parser.add_argument("--company")
    parser.add_argument("--year", type=int)
    parser.add_argument("--document-type", action="append", dest="document_types")
    parser.add_argument("-k", type=int, default=5)
    args = parser.parse_args()

    rows = retrieve(
        args.question,
        company=args.company,
        year_start=args.year,
        year_end=args.year,
        document_types=args.document_types,
        k=args.k,
    )

    if not rows:
        print("Nenhum chunk encontrado.")
        return

    for row in rows:
        excerpt = " ".join(row.text.split())[:260]
        print(
            f"{row.score:.4f} | {row.company} {row.year} | "
            f"{row.title} p.{row.page} | {excerpt}"
        )


if __name__ == "__main__":
    main()

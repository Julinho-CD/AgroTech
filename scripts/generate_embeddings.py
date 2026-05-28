from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "SITE"
sys.path.insert(0, str(SITE))

from agrotech.config import settings
from agrotech.db.postgres import connect
from agrotech.db.repositories import iter_chunks_for_embedding, upsert_chunk_embeddings
from agrotech.rag.embedding_models import BGE_M3_MODEL, embed_texts


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera embeddings versionados para chunks ja ingeridos.")
    parser.add_argument("--model", default=BGE_M3_MODEL, help="Modelo de embedding. Padrao: BAAI/bge-m3.")
    parser.add_argument("--version", default=settings.embedding_version, help="Versao logica do embedding.")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    os.environ["AGROTECH_EMBEDDING_MODEL"] = args.model
    with connect() as conn:
        chunks = iter_chunks_for_embedding(
            conn,
            missing_model=args.model,
            missing_version=args.version,
            limit=args.limit,
        )
        total = len(chunks)
        if total == 0:
            raise SystemExit("Nenhum chunk encontrado. Execute a ingestao antes de gerar embeddings.")

        for start in range(0, total, args.batch_size):
            batch = chunks[start : start + args.batch_size]
            texts = [str(item["chunk_text"]) for item in batch]
            vectors = embed_texts(texts, model_name=args.model)
            rows = [
                (int(item["chunk_id"]), int(item["document_id"]), vector)
                for item, vector in zip(batch, vectors)
            ]
            upsert_chunk_embeddings(
                conn,
                rows,
                embedding_model=args.model,
                embedding_version=args.version,
            )
            conn.commit()
            print(f"Embeddings {args.model} {args.version}: {min(start + args.batch_size, total)}/{total}")


if __name__ == "__main__":
    main()

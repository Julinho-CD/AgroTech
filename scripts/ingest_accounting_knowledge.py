from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "SITE"
sys.path.insert(0, str(SITE))

from agrotech.db.postgres import connect
from agrotech.db.repositories import replace_document_chunks, upsert_document
from agrotech.domain import Chunk, DocumentMetadata
from agrotech.ingestion.metadata_extractor import (
    ACCOUNTING_KNOWLEDGE_VERSION,
    ACCOUNTING_SOURCE,
    build_cpc_chunks,
    cpc_document_metadata,
    selected_cpc_paths,
)
from agrotech.ingestion.pdf_loader import load_pdf_pages
from agrotech.rag.embeddings import hashing_embedding


RAW_ROOT = ROOT / "data" / "accounting_knowledge" / "raw" / "cpc_contexto_contabil_selecionado"
PROCESSED_ROOT = ROOT / "data" / "accounting_knowledge" / "processed"


def _ensure_schema(conn: object) -> None:
    schema = SITE / "agrotech" / "db" / "schema.sql"
    with conn.cursor() as cur:
        cur.execute(schema.read_text(encoding="utf-8"))


def load_cpc_document(path: Path) -> tuple[DocumentMetadata, list[Chunk], dict[str, object]]:
    metadata = cpc_document_metadata(path)
    document_id = metadata["cpc_number"].lower().replace(" ", "-")
    document = DocumentMetadata(
        id=f"cpc-{document_id}",
        title=str(metadata["title"]),
        company=ACCOUNTING_SOURCE,
        year=2024,
        document_type=str(metadata["document_type"]),
        path=path,
        source=str(metadata["file_name"]),
        source_scope=str(metadata["source_scope"]),
        allowed_usage=str(metadata["allowed_usage"]),
        is_financial_fact_source=False,
        accounting_priority=str(metadata["accounting_priority"]),
        cpc_number=str(metadata["cpc_number"]),
        cpc_title=str(metadata["cpc_title"]),
        topic=str(metadata["topic"]),
        version=str(metadata["version"]),
        metadata={
            "file_name": metadata["file_name"],
            "source": metadata["source"],
            "manifest": str(RAW_ROOT / "MANIFESTO_DOCUMENTOS_SELECIONADOS.md"),
        },
    )
    pages = load_pdf_pages(path)
    if not pages:
        pages = [(1, f"Documento contabil disponivel para consulta metodologica: {metadata['title']}.")]
    chunks = build_cpc_chunks(document, pages, metadata)
    return document, chunks, metadata


def main() -> None:
    if not RAW_ROOT.exists():
        raise SystemExit(f"Pasta de CPCs nao encontrada: {RAW_ROOT}")
    PROCESSED_ROOT.mkdir(parents=True, exist_ok=True)
    cpc_paths = selected_cpc_paths(RAW_ROOT)
    if not cpc_paths:
        raise SystemExit(f"Nenhum PDF CPC encontrado em {RAW_ROOT}")

    summary = {
        "version": ACCOUNTING_KNOWLEDGE_VERSION,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "manifest": str(RAW_ROOT / "MANIFESTO_DOCUMENTOS_SELECIONADOS.md"),
        "documents": [],
    }

    with connect() as conn:
        _ensure_schema(conn)
        for path in cpc_paths:
            document, chunks, metadata = load_cpc_document(path)
            embeddings = [hashing_embedding(chunk.text) for chunk in chunks]
            document_id = upsert_document(conn, document)
            replace_document_chunks(conn, document_id, chunks, embeddings)
            summary["documents"].append(
                {
                    "title": document.title,
                    "file_name": path.name,
                    "document_type": document.document_type,
                    "accounting_priority": document.accounting_priority,
                    "allowed_usage": document.allowed_usage,
                    "is_financial_fact_source": document.is_financial_fact_source,
                    "cpc_number": document.cpc_number,
                    "topic": document.topic,
                    "chunks": len(chunks),
                    "metadata": metadata,
                }
            )
            print(
                "Ingerido CPC: "
                f"{document.title} ({document.accounting_priority}, {document.topic}, {len(chunks)} chunks)."
            )
        conn.commit()

    (PROCESSED_ROOT / "cpc_ingestion_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()

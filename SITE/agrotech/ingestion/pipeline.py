from __future__ import annotations

from functools import lru_cache

from agrotech.documents import list_documents
from agrotech.domain import Chunk
from agrotech.ingestion.chunker import build_chunks
from agrotech.ingestion.pdf_loader import load_pdf_pages


@lru_cache(maxsize=1)
def load_financial_chunks() -> tuple[Chunk, ...]:
    chunks: list[Chunk] = []
    for document in list_documents():
        pages = load_pdf_pages(document.path)
        if not pages:
            pages = [(1, f"Documento disponivel para consulta: {document.title}.")]
        chunks.extend(build_chunks(document, pages))
    return tuple(chunks)


def clear_ingestion_cache() -> None:
    load_financial_chunks.cache_clear()


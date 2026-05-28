from __future__ import annotations

import hashlib

from agrotech.config import settings
from agrotech.domain import Chunk, DocumentMetadata


def chunk_text(
    text: str,
    *,
    chunk_size: int | None = None,
    overlap: int | None = None,
) -> list[str]:
    size = chunk_size or settings.chunk_size
    step_back = overlap if overlap is not None else settings.chunk_overlap
    cleaned = " ".join((text or "").split())
    if not cleaned:
        return []
    if len(cleaned) <= size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(start + size, len(cleaned))
        if end < len(cleaned):
            boundary = cleaned.rfind(" ", start + int(size * 0.7), end)
            if boundary > start:
                end = boundary
        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(cleaned):
            break
        start = max(0, end - step_back)
    return chunks


def build_chunks(document: DocumentMetadata, pages: list[tuple[int, str]]) -> list[Chunk]:
    chunks: list[Chunk] = []
    for page, text in pages:
        for index, chunk in enumerate(chunk_text(text)):
            raw_id = f"{document.id}:{page}:{index}:{chunk[:80]}"
            chunk_id = hashlib.sha1(raw_id.encode("utf-8")).hexdigest()
            chunks.append(
                Chunk(
                    id=chunk_id,
                    document_id=document.id,
                    title=document.title,
                    company=document.company,
                    year=document.year,
                    document_type=document.document_type,
                    page=page,
                    chunk_index=index,
                    text=chunk,
                )
            )
    return chunks


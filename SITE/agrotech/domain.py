from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class DocumentMetadata:
    id: str
    title: str
    company: str
    year: int
    document_type: str
    path: Path
    source: str | None = None
    source_scope: str | None = None
    allowed_usage: str | None = None
    is_financial_fact_source: bool | None = None
    accounting_priority: str | None = None
    cpc_number: str | None = None
    cpc_title: str | None = None
    topic: str | None = None
    version: str | None = None
    metadata: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["path"] = str(self.path)
        return data


@dataclass(frozen=True)
class Chunk:
    id: str
    document_id: str
    title: str
    company: str
    year: int
    document_type: str
    page: int
    chunk_index: int
    text: str
    score: float = 0.0
    vector_score: float | None = None
    text_score: float | None = None
    storage_id: int | None = None
    section: str | None = None
    subsection: str | None = None
    cpc_number: str | None = None
    cpc_item: str | None = None
    accounting_priority: str | None = None
    topic: str | None = None
    allowed_usage: str | None = None
    source_scope: str | None = None
    is_financial_fact_source: bool | None = None
    metadata: dict[str, Any] | None = None

    def source_dict(self) -> dict[str, Any]:
        return {
            "document_id": self.document_id,
            "chunk_id": self.storage_id or self.id,
            "document_title": self.title,
            "company": self.company,
            "year": self.year,
            "document_type": self.document_type,
            "page": self.page,
            "section": self.section,
            "subsection": self.subsection,
            "cpc_number": self.cpc_number,
            "cpc_item": self.cpc_item,
            "accounting_priority": self.accounting_priority,
            "topic": self.topic,
            "allowed_usage": self.allowed_usage,
            "source_scope": self.source_scope,
            "is_financial_fact_source": self.is_financial_fact_source,
            "chunk_index": self.chunk_index,
            "score": round(self.score, 4),
            "vector_score": round(self.vector_score, 4) if self.vector_score is not None else None,
            "text_score": round(self.text_score, 4) if self.text_score is not None else None,
            "chunk_excerpt": excerpt(self.text),
        }


def excerpt(text: str, limit: int = 480) -> str:
    cleaned = " ".join((text or "").split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3].rstrip() + "..."

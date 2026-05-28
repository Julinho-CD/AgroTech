from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from .config import settings
from .domain import DocumentMetadata


COMPANY_ALIASES = {
    "BRASILAGRO": "BrasilAgro",
    "BOA SAFRA": "Boa Safra",
    "BOA SAFRA SEMENTES": "Boa Safra",
    "POMIFRUTAS": "Pomifrutas",
    "POMIFRUTAS SA": "Pomifrutas",
    "SLC AGRICOLA": "SLC Agrícola",
    "SLC AGRICOLA SA": "SLC Agrícola",
    "SLC AGRÍCOLA": "SLC Agrícola",
    "SLC AGRÍCOLA SA": "SLC Agrícola",
}


def _repair_mojibake(value: str) -> str:
    try:
        return value.encode("latin1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return value


def _normalize_name(value: str) -> str:
    value = _repair_mojibake(value or "")
    normalized = unicodedata.normalize("NFKD", value or "")
    without_accents = "".join(char for char in normalized if not unicodedata.combining(char))
    without_punctuation = re.sub(r"[^A-Z0-9]+", " ", without_accents.upper())
    return re.sub(r"\s+", " ", without_punctuation).strip()


def _slug(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value or "")
    without_accents = "".join(char for char in normalized if not unicodedata.combining(char))
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", without_accents.lower()).strip("-")
    return slug or "documento"


def _parse_pdf_name(path: Path) -> tuple[str, int]:
    stem = _normalize_name(path.stem)
    year_match = re.search(r"(20\d{2})", stem)
    year = int(year_match.group(1)) if year_match else 0

    company = "Empresa nao identificada"
    for raw, label in COMPANY_ALIASES.items():
        if _normalize_name(raw) in stem:
            company = label
            break
    return company, year


def list_documents(data_dir: Path | None = None) -> list[DocumentMetadata]:
    base = data_dir or settings.data_dir
    if not base.exists():
        return []

    documents: list[DocumentMetadata] = []
    for path in sorted(base.glob("*.pdf")):
        company, year = _parse_pdf_name(path)
        doc_id = f"{_slug(company)}-{year}"
        title = f"DRE {company} {year}" if year else path.stem
        documents.append(
            DocumentMetadata(
                id=doc_id,
                title=title,
                company=company,
                year=year,
                document_type="financial_primary",
                path=path,
                source=path.name,
            )
        )
    return documents


def list_companies() -> list[dict[str, object]]:
    by_company: dict[str, set[int]] = {}
    for document in list_documents():
        by_company.setdefault(document.company, set()).add(document.year)

    return [
        {"name": company, "years": sorted(years)}
        for company, years in sorted(by_company.items())
    ]

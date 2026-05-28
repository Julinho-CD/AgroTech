from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re

from agrotech.accounting.models import DreLine
from agrotech.accounting.normalization import normalize_account, normalize_text
from agrotech.domain import DocumentMetadata


ACCOUNT_CODE_RE = re.compile(r"^\d(?:\.\d{2})+$")
DATE_RANGE_RE = re.compile(r"\d{2}/\d{2}/\d{4}\s+[aà]\s+\d{2}/\d{2}/(20\d{2})", re.I)
NUMBER_RE = re.compile(r"^\(?-?\d{1,3}(?:\.\d{3})*(?:,\d+)?\)?$")


def parse_dre_lines(document: DocumentMetadata, pages: list[tuple[int, str]]) -> list[DreLine]:
    parsed: list[DreLine] = []
    for page_number, text in pages:
        if not _looks_like_income_statement(text):
            continue
        years = _period_years(text, document.year)
        basis = _basis(text)
        unit = _unit(text)
        parsed.extend(_parse_statement_page(document, page_number, text, years, basis, unit))
    return _dedupe(parsed)


def _parse_statement_page(
    document: DocumentMetadata,
    page_number: int,
    text: str,
    years: list[int],
    basis: str,
    unit: str,
) -> list[DreLine]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    rows: list[DreLine] = []
    index = 0
    while index < len(lines):
        current = lines[index]
        if not ACCOUNT_CODE_RE.match(current):
            index += 1
            continue

        account_code = current
        index += 1
        description_parts: list[str] = []
        value_tokens: list[str] = []

        while index < len(lines):
            candidate = lines[index]
            if ACCOUNT_CODE_RE.match(candidate):
                break
            if NUMBER_RE.match(candidate):
                value_tokens.append(candidate)
                if len(value_tokens) >= len(years):
                    index += 1
                    break
            elif value_tokens:
                break
            elif not _is_header_noise(candidate):
                description_parts.append(candidate)
            index += 1

        description = " ".join(description_parts).strip()
        if not description or not value_tokens:
            continue

        normalized_account = normalize_account(description, account_code)
        for year, raw_value in zip(years, value_tokens):
            rows.append(
                DreLine(
                    document_id=document.id,
                    company=document.company,
                    year=document.year,
                    title=document.title,
                    account_code=account_code,
                    account_description=description,
                    normalized_account=normalized_account,
                    period_year=year,
                    period_label=str(year),
                    amount=_parse_number(raw_value),
                    unit=unit,
                    basis=basis,
                    page_number=page_number,
                )
            )
    return rows


def _looks_like_income_statement(text: str) -> bool:
    normalized = normalize_text(text)
    return (
        "demonstracao do resultado" in normalized
        and "codigo da conta" in normalized
        and "descricao da conta" in normalized
    )


def _period_years(text: str, document_year: int) -> list[int]:
    years: list[int] = []
    for year_text in DATE_RANGE_RE.findall(normalize_text(text)):
        year = int(year_text)
        if year not in years:
            years.append(year)
    if years:
        return years[:3]
    fallback = document_year or 0
    return [year for year in (fallback, fallback - 1, fallback - 2) if year > 0]


def _basis(text: str) -> str:
    normalized = normalize_text(text[:800])
    if "dfs consolidadas" in normalized or "consolidado" in normalized:
        return "Consolidado"
    if "dfs individuais" in normalized or "controladora" in normalized:
        return "Controladora"
    return "Documento"


def _unit(text: str) -> str:
    normalized = normalize_text(text[:800])
    if "reais mil" in normalized or "r$ mil" in normalized:
        return "R$ mil"
    if "reais" in normalized:
        return "R$"
    return "Unidade nao informada"


def _parse_number(raw_value: str) -> Decimal | None:
    value = raw_value.strip()
    negative = value.startswith("(") and value.endswith(")")
    if negative:
        value = value[1:-1]
    value = value.replace(".", "").replace(",", ".")
    try:
        parsed = Decimal(value)
    except InvalidOperation:
        return None
    return -parsed if negative else parsed


def _is_header_noise(line: str) -> bool:
    normalized = normalize_text(line)
    return normalized in {
        "codigo da",
        "conta",
        "descricao da conta",
        "ultimo exercicio",
        "penultimo exercicio",
        "antepenultimo exercicio",
    } or "pagina:" in normalized or "versao :" in normalized


def _dedupe(lines: list[DreLine]) -> list[DreLine]:
    seen: set[tuple[str, str, int, str, int]] = set()
    unique: list[DreLine] = []
    for line in lines:
        key = (
            line.document_id,
            line.account_code,
            line.period_year,
            line.basis,
            line.page_number,
        )
        if key in seen:
            continue
        seen.add(key)
        unique.append(line)
    return unique


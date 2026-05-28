from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any

from agrotech.domain import Chunk


FINANCIAL_EVIDENCE_TYPES = {"financial_primary", "financial_context", "dre"}
BUSINESS_GUIDANCE_TYPES = {"business_guide"}
ECONOMIC_CONTEXT_TYPES = {"economic_context", "sector_context", "policy_context"}
ACCOUNTING_TYPES = {"accounting_knowledge", "accounting_standard", "accounting_methodology", "agro_accounting"}

ESSENTIAL_CPCS = {
    "CPC 00 R2",
    "CPC 01 R1",
    "CPC 06 R2",
    "CPC 16 R1",
    "CPC 26 R1",
    "CPC 27",
    "CPC 29",
    "CPC 32",
    "CPC 40 R1",
    "CPC 46",
    "CPC 47",
    "CPC 48",
}
COMPLEMENTARY_CPCS = {
    "CPC 03 R2",
    "CPC 09 R1",
    "CPC 12 R1",
    "CPC 20 R1",
    "CPC 23",
    "CPC 24",
    "CPC 25",
    "CPC 28",
}
AGRO_CPCS = {"CPC 29", "CPC 46", "CPC 16 R1"}
AGRO_TOPICS = {"biological_assets_agriculture", "fair_value_measurement", "inventories_costs"}
FINANCIAL_INSTRUMENT_CPCS = {"CPC 48", "CPC 40 R1"}
BORROWING_CPCS = {"CPC 20 R1"}
IMPAIRMENT_CPCS = {"CPC 01 R1", "CPC 27", "CPC 28"}


@dataclass(frozen=True)
class EvidencePackage:
    question: str
    route: dict[str, Any]
    response_depth: str
    structured_financial_data: list[dict[str, Any]] = field(default_factory=list)
    calculated_indicators: list[dict[str, Any]] = field(default_factory=list)
    financial_evidence_chunks: list[Chunk] = field(default_factory=list)
    company_narrative_chunks: list[Chunk] = field(default_factory=list)
    accounting_standard_chunks: list[Chunk] = field(default_factory=list)
    accounting_methodology_chunks: list[Chunk] = field(default_factory=list)
    agro_accounting_chunks: list[Chunk] = field(default_factory=list)
    business_guidance_chunks: list[Chunk] = field(default_factory=list)
    economic_context_chunks: list[Chunk] = field(default_factory=list)
    complementary_accounting_chunks: list[Chunk] = field(default_factory=list)
    sources_by_type: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    limitations: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def all_chunks(self) -> list[Chunk]:
        return _dedupe_chunks(
            [
                *self.financial_evidence_chunks,
                *self.company_narrative_chunks,
                *self.accounting_standard_chunks,
                *self.accounting_methodology_chunks,
                *self.agro_accounting_chunks,
                *self.business_guidance_chunks,
                *self.economic_context_chunks,
                *self.complementary_accounting_chunks,
            ]
        )

    def source_list(self) -> list[dict[str, Any]]:
        rows = []
        seen: set[str] = set()
        for key in [
            "structured_financial_data",
            "financial_evidence",
            "company_narrative",
            "accounting_standard",
            "accounting_methodology",
            "agro_accounting",
            "business_guidance",
            "economic_context",
            "complementary_accounting",
        ]:
            for row in self.sources_by_type.get(key, []):
                identity = f"{row.get('document_id')}:{row.get('chunk_id')}:{row.get('page')}:{key}"
                if key != "structured_financial_data":
                    identity = f"{row.get('document_id')}:{row.get('chunk_id')}:{row.get('page')}"
                if identity in seen:
                    continue
                seen.add(identity)
                rows.append(row)
        return rows


def build_evidence_package(
    *,
    question: str,
    route: dict[str, Any],
    response_depth: str,
    chunks: list[Chunk],
    accounting_analysis: dict[str, Any] | None = None,
    structured_sources: list[dict[str, Any]] | None = None,
) -> EvidencePackage:
    structured_rows = []
    calculated_rows = []
    limitations = []
    warnings = []
    if accounting_analysis:
        structured_rows = [
            row for row in accounting_analysis.get("data_rows", []) if isinstance(row, dict)
        ]
        calculated_rows = [
            row for row in accounting_analysis.get("calculations", []) if isinstance(row, dict)
        ]
        limitations = [str(item) for item in accounting_analysis.get("limitations", [])]

    financial_evidence: list[Chunk] = []
    company_narrative: list[Chunk] = []
    accounting_standard: list[Chunk] = []
    accounting_methodology: list[Chunk] = []
    agro_accounting: list[Chunk] = []
    business_guidance: list[Chunk] = []
    economic_context: list[Chunk] = []
    complementary_accounting: list[Chunk] = []

    for chunk in _dedupe_chunks(chunks):
        document_type = chunk.document_type
        if document_type in FINANCIAL_EVIDENCE_TYPES:
            if _is_company_narrative(chunk):
                company_narrative.append(chunk)
            else:
                financial_evidence.append(chunk)
            continue
        if document_type in BUSINESS_GUIDANCE_TYPES:
            business_guidance.append(chunk)
            continue
        if document_type in ECONOMIC_CONTEXT_TYPES:
            economic_context.append(chunk)
            continue
        if document_type in ACCOUNTING_TYPES:
            code = cpc_code(chunk)
            priority = chunk.accounting_priority
            if document_type == "accounting_methodology":
                accounting_methodology.append(chunk)
            elif document_type == "agro_accounting" or chunk.topic in AGRO_TOPICS or code in AGRO_CPCS:
                agro_accounting.append(chunk)
                if priority == "complementary" or code in COMPLEMENTARY_CPCS:
                    complementary_accounting.append(chunk)
                else:
                    accounting_standard.append(chunk)
            elif priority == "complementary" or code in COMPLEMENTARY_CPCS:
                complementary_accounting.append(chunk)
            elif document_type == "accounting_standard" or code in ESSENTIAL_CPCS:
                accounting_standard.append(chunk)
            else:
                accounting_methodology.append(chunk)
            continue

    if accounting_standard or complementary_accounting or agro_accounting:
        warnings.append("CPCs foram classificados como metodologia contabil, nunca como fonte de valores financeiros da empresa.")
    if business_guidance:
        warnings.append("Guias de gestao foram classificados como apoio recomendativo, nunca como fato financeiro da empresa.")

    sources_by_type = {
        "structured_financial_data": structured_sources or [],
        "financial_evidence": [chunk.source_dict() for chunk in financial_evidence],
        "company_narrative": [chunk.source_dict() for chunk in company_narrative],
        "accounting_standard": [chunk.source_dict() for chunk in accounting_standard],
        "accounting_methodology": [chunk.source_dict() for chunk in accounting_methodology],
        "agro_accounting": [chunk.source_dict() for chunk in agro_accounting],
        "business_guidance": [chunk.source_dict() for chunk in business_guidance],
        "economic_context": [chunk.source_dict() for chunk in economic_context],
        "complementary_accounting": [chunk.source_dict() for chunk in complementary_accounting],
    }

    return EvidencePackage(
        question=question,
        route=route,
        response_depth=response_depth,
        structured_financial_data=structured_rows,
        calculated_indicators=calculated_rows,
        financial_evidence_chunks=financial_evidence,
        company_narrative_chunks=company_narrative,
        accounting_standard_chunks=_dedupe_chunks(accounting_standard),
        accounting_methodology_chunks=accounting_methodology,
        agro_accounting_chunks=_dedupe_chunks(agro_accounting),
        business_guidance_chunks=business_guidance,
        economic_context_chunks=economic_context,
        complementary_accounting_chunks=complementary_accounting,
        sources_by_type={key: value for key, value in sources_by_type.items() if value},
        limitations=limitations,
        warnings=warnings,
    )


def required_cpc_codes(question: str, category: str) -> set[str]:
    text = _normalize(question)
    codes: set[str] = set()
    if category in {"interpretive", "margin", "horizontal_analysis", "vertical_analysis"}:
        codes.update({"CPC 00 R2", "CPC 26 R1"})
    if _contains_any(text, ("ativo biologico", "ativos biologicos", "produto agricola", "valor justo", "estoque", "estoques", "safra")):
        codes.update(AGRO_CPCS)
    if _contains_any(text, ("valor justo", "mensuracao")):
        codes.add("CPC 46")
    if _contains_any(text, ("estoque", "estoques", "custos", "custo")):
        codes.add("CPC 16 R1")
    if _contains_any(text, ("resultado financeiro", "divida", "dividas", "derivativo", "derivativos", "risco financeiro", "riscos financeiros")):
        codes.update(FINANCIAL_INSTRUMENT_CPCS)
    if _contains_any(text, ("emprestimo", "emprestimos", "financiamento", "financiamentos", "custos de emprestimos")):
        codes.add("CPC 20 R1")
    if _contains_any(text, ("impairment", "perda", "perdas", "recuperavel", "ativo produtivo", "ativos produtivos")):
        codes.update({"CPC 01 R1", "CPC 27"})
    if _contains_any(text, ("propriedade para investimento", "propriedades para investimento")):
        codes.add("CPC 28")
    return codes


def cpc_code(chunk: Chunk) -> str | None:
    if chunk.cpc_number:
        return chunk.cpc_number
    return cpc_code_from_text(f"{chunk.title} {chunk.section or ''} {chunk.text[:160]}")


def cpc_code_from_text(value: str) -> str | None:
    normalized = _normalize(value).upper()
    match = re.search(r"CPC[_\s-]*(\d{2})(?:[_\s-]*(R\d))?", normalized)
    if not match:
        return None
    number, revision = match.groups()
    code = f"CPC {number}"
    if revision:
        code = f"{code} {revision}"
    return code


def _dedupe_chunks(chunks: list[Chunk]) -> list[Chunk]:
    seen = set()
    unique = []
    for chunk in chunks:
        key = str(chunk.storage_id or chunk.id)
        if key in seen:
            continue
        seen.add(key)
        unique.append(chunk)
    return unique


def _is_company_narrative(chunk: Chunk) -> bool:
    text = _normalize(chunk.text)
    return not ("demonstracao do resultado" in text and "codigo da conta" in text)


def _contains_any(text: str, needles: tuple[str, ...]) -> bool:
    return any(needle in text for needle in needles)


def _normalize(value: str) -> str:
    import unicodedata

    normalized = unicodedata.normalize("NFKD", value or "")
    without_accents = "".join(char for char in normalized if not unicodedata.combining(char))
    return without_accents.lower()

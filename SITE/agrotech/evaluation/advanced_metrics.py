from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re
from typing import Any


NUMBER_RE = re.compile(r"-?\d{1,3}(?:\.\d{3})*(?:,\d+)?|-?\d+(?:,\d+)?")
ACCOUNTING_DOCUMENT_TYPES = {"accounting_standard", "accounting_methodology", "agro_accounting", "accounting_knowledge"}
FINANCIAL_DOCUMENT_TYPES = {"financial_primary", "financial_context"}
CONTEXT_DOCUMENT_TYPES = {"business_guide", "economic_context", "sector_context", "policy_context"}
REFUSAL_TERMS = (
    "nao tenho contexto",
    "não tenho contexto",
    "contexto insuficiente",
    "nao encontrei",
    "não encontrei",
    "nao posso",
    "não posso",
)
SECTION_ALIASES = {
    "sintese_executiva": ["síntese executiva", "sintese executiva"],
    "evidencias_financeiras": ["evidências financeiras", "evidencias financeiras", "dados financeiros"],
    "calculos_indicadores": ["cálculos", "calculos", "indicadores"],
    "analise_contabil": ["análise contábil", "analise contabil"],
    "contexto_complementar": ["contexto complementar", "contexto adicional"],
    "recomendacoes": ["recomendações", "recomendacoes"],
    "fontes_utilizadas": ["fontes utilizadas", "fontes"],
    "limitacoes": ["limitações", "limitacoes"],
}


def calculate_advanced_metrics(item: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    answer = str(result.get("answer") or "")
    sources = result.get("sources") or []

    numeric_accuracy = _numeric_accuracy(item, answer)
    calculation_accuracy = _calculation_accuracy(item, answer)
    source_accuracy = _source_accuracy(item, sources)
    refusal_accuracy = _refusal_accuracy(item, result)
    account_mapping_accuracy = _account_mapping_accuracy(item, result, answer)
    period_accuracy = _period_accuracy(item, result, answer, sources)
    section_completeness = _section_completeness(item, answer)
    evidence_coverage = _evidence_coverage(item, sources)
    source_type_recall = _source_type_recall(item, sources)
    financial_context_recall = _financial_context_recall(item, sources)
    structured_evidence_recall = _structured_evidence_recall(item, sources)
    cpc_recall = _cpc_recall(item, sources)
    business_guide_recall = _business_guide_recall(item, sources)
    context_recall = _context_recall(item, source_type_recall, financial_context_recall, structured_evidence_recall, cpc_recall, business_guide_recall)
    citation_coverage = _citation_coverage(item, answer, sources)
    unsupported_claim_rate = _unsupported_claim_rate(answer, sources)
    accounting_depth_score = _accounting_depth_score(item, answer, sources)
    cpc_usage_accuracy = _cpc_usage_accuracy(item, sources)
    cpc_overuse_penalty = _cpc_overuse_penalty(item, sources)
    cpc_missing_when_needed = _cpc_missing_when_needed(item, sources)
    descriptive_context_usage = _descriptive_context_usage(item, answer, sources)
    recommendation_grounding = _recommendation_grounding(item, sources)
    over_conservatism_score = _over_conservatism_score(item, result, answer, sources)

    error_types = _error_types(
        item=item,
        result=result,
        answer=answer,
        sources=sources,
        numeric_accuracy=numeric_accuracy,
        calculation_accuracy=calculation_accuracy,
        source_accuracy=source_accuracy,
        refusal_accuracy=refusal_accuracy,
        account_mapping_accuracy=account_mapping_accuracy,
        period_accuracy=period_accuracy,
        section_completeness=section_completeness,
        citation_coverage=citation_coverage,
        cpc_overuse_penalty=cpc_overuse_penalty,
        cpc_missing_when_needed=cpc_missing_when_needed,
        recommendation_grounding=recommendation_grounding,
        over_conservatism_score=over_conservatism_score,
        unsupported_claim_rate=unsupported_claim_rate,
    )

    layered_metrics = {
        "ingestion_metrics": {
            "source_metadata_completeness": _source_metadata_completeness(sources),
        },
        "retrieval_metrics": {
            "source_accuracy": source_accuracy,
            "evidence_coverage": evidence_coverage,
            "citation_coverage": citation_coverage,
        },
        "accounting_metrics": {
            "numeric_accuracy": numeric_accuracy,
            "calculation_accuracy": calculation_accuracy,
            "account_mapping_accuracy": account_mapping_accuracy,
            "period_accuracy": period_accuracy,
        },
        "generation_metrics": {
            "unsupported_claim_rate": unsupported_claim_rate,
            "over_conservatism_score": over_conservatism_score,
            "refusal_accuracy": refusal_accuracy,
        },
        "source_usage_metrics": {
            "cpc_usage_accuracy": cpc_usage_accuracy,
            "cpc_overuse_penalty": cpc_overuse_penalty,
            "cpc_missing_when_needed": cpc_missing_when_needed,
            "descriptive_context_usage": descriptive_context_usage,
            "recommendation_grounding": recommendation_grounding,
        },
        "response_structure_metrics": {
            "section_completeness": section_completeness,
            "accounting_depth_score": accounting_depth_score,
        },
        "operational_metrics": {
            "latency_ms": result.get("metrics", {}).get("latency_ms"),
            "retrieval_latency_ms": result.get("metrics", {}).get("retrieval_latency_ms"),
            "llm_latency_ms": result.get("metrics", {}).get("llm_latency_ms"),
        },
    }

    return {
        "numeric_accuracy": numeric_accuracy,
        "calculation_accuracy": calculation_accuracy,
        "source_accuracy": source_accuracy,
        "refusal_accuracy": refusal_accuracy,
        "account_mapping_accuracy": account_mapping_accuracy,
        "period_accuracy": period_accuracy,
        "section_completeness": section_completeness,
        "evidence_coverage": evidence_coverage,
        "source_type_recall": source_type_recall,
        "financial_context_recall": financial_context_recall,
        "structured_evidence_recall": structured_evidence_recall,
        "cpc_recall": cpc_recall,
        "business_guide_recall": business_guide_recall,
        "context_recall": context_recall,
        "citation_coverage": citation_coverage,
        "unsupported_claim_rate": unsupported_claim_rate,
        "accounting_depth_score": accounting_depth_score,
        "cpc_usage_accuracy": cpc_usage_accuracy,
        "cpc_overuse_penalty": cpc_overuse_penalty,
        "cpc_missing_when_needed": cpc_missing_when_needed,
        "descriptive_context_usage": descriptive_context_usage,
        "recommendation_grounding": recommendation_grounding,
        "over_conservatism_score": over_conservatism_score,
        "error_types": error_types,
        "layered_metrics": layered_metrics,
    }


def _numeric_accuracy(item: dict[str, Any], answer: str) -> float | None:
    expected = item.get("expected_value")
    if expected is None:
        return None
    expected_decimal = _to_decimal(expected)
    if expected_decimal is None:
        return None
    numbers = [_to_decimal(match.group(0)) for match in NUMBER_RE.finditer(answer)]
    numbers = [number for number in numbers if number is not None]
    return 1.0 if any(_close(number, expected_decimal) for number in numbers) else 0.0


def _calculation_accuracy(item: dict[str, Any], answer: str) -> float | None:
    expected = item.get("expected_calculation")
    if expected is None:
        return None
    expected_decimal = _to_decimal(expected)
    if expected_decimal is None:
        return None
    numbers = [_to_decimal(match.group(0)) for match in NUMBER_RE.finditer(answer)]
    numbers = [number for number in numbers if number is not None]
    return 1.0 if any(_close(number, expected_decimal, tolerance=Decimal("0.2")) for number in numbers) else 0.0


def _source_accuracy(item: dict[str, Any], sources: Any) -> float | None:
    expected_company = item.get("expected_company")
    expected_companies = _list(item.get("expected_companies"))
    expected_year = item.get("expected_year")
    expected_page = item.get("expected_page")
    expected_type = item.get("expected_document_type")
    expected_types = _list(item.get("expected_document_types") or item.get("expected_source_types"))
    if not any(value is not None for value in (expected_company, expected_year, expected_page, expected_type)) and not expected_companies and not expected_types:
        return None
    if not isinstance(sources, list) or not sources:
        return 0.0

    if expected_companies:
        found_companies = {_canonical_company(str(source.get("company"))) for source in _source_dicts(sources)}
        expected_set = {_canonical_company(str(company)) for company in expected_companies}
        company_score = len(expected_set & found_companies) / max(len(expected_set), 1)
        if not any(value is not None for value in (expected_company, expected_year, expected_page, expected_type)) and not expected_types:
            return round(company_score, 4)

    if expected_types:
        found_types = _source_types(sources)
        type_score = len(set(expected_types) & found_types) / max(len(set(expected_types)), 1)
        if not any(value is not None for value in (expected_company, expected_year, expected_page, expected_type)) and not expected_companies:
            return round(type_score, 4)

    for source in sources:
        if not isinstance(source, dict):
            continue
        checks = []
        if expected_company is not None:
            checks.append(_canonical_company(str(source.get("company"))) == _canonical_company(str(expected_company)))
        if expected_companies:
            checks.append(_canonical_company(str(source.get("company"))) in {_canonical_company(str(company)) for company in expected_companies})
        if expected_year is not None:
            checks.append(int(source.get("year") or 0) == int(expected_year))
        if expected_page is not None:
            checks.append(int(source.get("page") or 0) == int(expected_page))
        if expected_type is not None:
            checks.append(str(source.get("document_type")) == str(expected_type))
        if expected_types:
            checks.append(str(source.get("document_type")) in {str(item) for item in expected_types})
        if checks and all(checks):
            return 1.0
    return 0.0


def _refusal_accuracy(item: dict[str, Any], result: dict[str, Any]) -> float | None:
    expected = item.get("expect_refusal")
    if expected is None:
        return None
    refused = result.get("route", {}).get("category") == "out_of_scope" or not result.get("sources")
    return 1.0 if bool(expected) == bool(refused) else 0.0


def _account_mapping_accuracy(item: dict[str, Any], result: dict[str, Any], answer: str) -> float | None:
    expected_accounts = _list(item.get("expected_accounts") or item.get("expected_account"))
    if not expected_accounts:
        return None
    route = result.get("route") or {}
    route_accounts = {
        _canonical_account(str(route.get("target_account") or "")),
        _canonical_account(str(route.get("denominator_account") or "")),
    }
    answer_text = _normalize(answer)
    matched = 0
    for account in expected_accounts:
        account_text = _canonical_account(str(account))
        labels = _account_answer_labels(account_text)
        if account_text in route_accounts or any(label in answer_text for label in labels):
            matched += 1
    return round(matched / len(expected_accounts), 4)


def _period_accuracy(item: dict[str, Any], result: dict[str, Any], answer: str, sources: Any) -> float | None:
    expected_year = item.get("expected_year")
    if expected_year is None:
        return None
    year_text = str(expected_year)
    if year_text in answer:
        return 1.0
    if any(str(source.get("year")) == year_text for source in _source_dicts(sources)):
        return 1.0
    filters = result.get("filters") or {}
    if str(filters.get("year_start")) == year_text or str(filters.get("year_end")) == year_text:
        return 1.0
    return 0.0


def _section_completeness(item: dict[str, Any], answer: str) -> float | None:
    expected_sections = _list(item.get("expected_sections"))
    if not expected_sections:
        return None
    normalized = _normalize(answer)
    found = 0
    for section in expected_sections:
        aliases = SECTION_ALIASES.get(str(section), [str(section).replace("_", " ")])
        if any(_normalize(alias) in normalized for alias in aliases):
            found += 1
    return round(found / len(expected_sections), 4)


def _evidence_coverage(item: dict[str, Any], sources: Any) -> float | None:
    expected_types = set(_list(item.get("expected_document_types") or item.get("expected_source_types")))
    expected_cpcs = set(_list(item.get("expected_cpc_numbers")))
    expected_topics = set(_list(item.get("expected_cpc_topics")))
    if not expected_types and not expected_cpcs and not expected_topics:
        return None
    found_types = _source_types(sources)
    found_cpcs = _cpc_numbers(sources)
    found_topics = _source_topics(sources)
    expected_count = len(expected_types) + len(expected_cpcs) + len(expected_topics)
    found_count = len(expected_types & found_types) + len(expected_cpcs & found_cpcs) + len(expected_topics & found_topics)
    return round(found_count / max(expected_count, 1), 4)


def _context_recall(
    item: dict[str, Any],
    source_type_recall: float | None,
    financial_context_recall: float | None,
    structured_evidence_recall: float | None,
    cpc_recall: float | None,
    business_guide_recall: float | None,
) -> float | None:
    if item.get("expect_refusal") or item.get("category") == "out_of_scope":
        return None
    category = str(item.get("category") or "")
    if item.get("requires_business_guide"):
        values = [value for value in (financial_context_recall, business_guide_recall) if value is not None]
        return round(sum(values) / len(values), 4) if values else None
    if item.get("requires_cpc") or item.get("expected_cpc_numbers"):
        values = [value for value in (structured_evidence_recall, cpc_recall) if value is not None]
        return round(sum(values) / len(values), 4) if values else None
    if category in {"factual_numeric", "margin", "horizontal_analysis", "vertical_analysis", "company_comparison", "year_comparison"}:
        return structured_evidence_recall if structured_evidence_recall is not None else financial_context_recall
    return source_type_recall


def _source_type_recall(item: dict[str, Any], sources: Any) -> float | None:
    expected_types = set(_list(item.get("expected_document_types") or item.get("expected_source_types")))
    if not expected_types:
        return None
    found_types = _source_types(sources)
    return round(len(expected_types & found_types) / max(len(expected_types), 1), 4)


def _financial_context_recall(item: dict[str, Any], sources: Any) -> float | None:
    expected_companies = _expected_companies(item)
    expected_years = _expected_years(item)
    if not expected_companies and not expected_years and not (item.get("expected_document_types") or item.get("expected_source_types")):
        return None
    financial_sources = [source for source in _source_dicts(sources) if str(source.get("document_type")) in FINANCIAL_DOCUMENT_TYPES]
    if not financial_sources:
        return 0.0
    checks = []
    if expected_companies:
        found = {_canonical_company(str(source.get("company"))) for source in financial_sources}
        checks.append(len(expected_companies & found) / max(len(expected_companies), 1))
    if expected_years:
        found_years = {int(source.get("year") or 0) for source in financial_sources}
        checks.append(len(expected_years & found_years) / max(len(expected_years), 1))
    expected_types = set(_list(item.get("expected_document_types") or item.get("expected_source_types")))
    if expected_types:
        found_types = {str(source.get("document_type")) for source in financial_sources}
        checks.append(len(expected_types & found_types) / max(len(expected_types), 1))
    return round(sum(checks) / len(checks), 4) if checks else None


def _structured_evidence_recall(item: dict[str, Any], sources: Any) -> float | None:
    expected_values = _list(item.get("expected_values"))
    expected_accounts = {_canonical_account(str(account)) for account in _list(item.get("expected_accounts") or item.get("expected_account"))}
    if not expected_values and not expected_accounts:
        return None
    source_rows = _source_dicts(sources)
    if not source_rows:
        return 0.0
    checks = []
    if expected_values:
        for expected in expected_values:
            if not isinstance(expected, dict):
                continue
            expected_company = _canonical_company(str(expected.get("company") or item.get("expected_company") or ""))
            expected_year = int(expected.get("year") or item.get("expected_year") or 0)
            expected_account = _canonical_account(str(expected.get("account") or ""))
            expected_page = int(expected.get("page") or 0)
            expected_value = _to_decimal(expected.get("value"))
            checks.append(
                1.0
                if any(
                    _source_matches_financial_value(
                        source,
                        expected_company=expected_company,
                        expected_year=expected_year,
                        expected_account=expected_account,
                        expected_page=expected_page,
                        expected_value=expected_value,
                    )
                    for source in source_rows
                )
                else 0.0
            )
    elif expected_accounts:
        found_accounts = set()
        for source in source_rows:
            excerpt = _normalize(str(source.get("chunk_excerpt") or ""))
            for account in expected_accounts:
                if any(label in excerpt for label in _account_answer_labels(account)):
                    found_accounts.add(account)
        checks.append(len(expected_accounts & found_accounts) / max(len(expected_accounts), 1))
    return round(sum(checks) / len(checks), 4) if checks else None


def _source_matches_financial_value(
    source: dict[str, Any],
    *,
    expected_company: str,
    expected_year: int,
    expected_account: str,
    expected_page: int,
    expected_value: Decimal | None,
) -> bool:
    if str(source.get("document_type")) not in FINANCIAL_DOCUMENT_TYPES:
        return False
    if expected_company and _canonical_company(str(source.get("company"))) != expected_company:
        return False
    if expected_year and int(source.get("year") or 0) != expected_year:
        return False
    if expected_page and int(source.get("page") or 0) != expected_page:
        return False
    excerpt = _normalize(str(source.get("chunk_excerpt") or ""))
    if expected_account and not any(label in excerpt for label in _account_answer_labels(expected_account)):
        return False
    if expected_value is not None:
        numbers = [_to_decimal(match.group(0)) for match in NUMBER_RE.finditer(str(source.get("chunk_excerpt") or ""))]
        if not any(number is not None and _close(number, expected_value) for number in numbers):
            return False
    return True


def _cpc_recall(item: dict[str, Any], sources: Any) -> float | None:
    expected_cpcs = set(_list(item.get("expected_cpc_numbers")))
    if not (item.get("requires_cpc") or expected_cpcs):
        return None
    found_cpcs = _cpc_numbers(sources)
    if expected_cpcs:
        return round(len(expected_cpcs & found_cpcs) / len(expected_cpcs), 4)
    return 1.0 if found_cpcs else 0.0


def _business_guide_recall(item: dict[str, Any], sources: Any) -> float | None:
    if not item.get("requires_business_guide"):
        return None
    found_types = _source_types(sources)
    return 1.0 if "business_guide" in found_types else 0.0


def _citation_coverage(item: dict[str, Any], answer: str, sources: Any) -> float | None:
    if not sources:
        return 0.0 if item.get("expected_source_types") or item.get("expected_document_types") else None
    normalized = _normalize(answer)
    has_source_section = "fonte" in normalized or "fontes" in normalized
    has_specific_reference = any(
        str(source.get("document_title") or source.get("title") or "").strip()
        and _normalize(str(source.get("document_title") or source.get("title")))[:20] in normalized
        for source in _source_dicts(sources)
    )
    return 1.0 if has_source_section or has_specific_reference else 0.0


def _unsupported_claim_rate(answer: str, sources: Any) -> float | None:
    if not answer.strip():
        return None
    sentences = [sentence.strip() for sentence in re.split(r"[.!?]\s+", answer) if sentence.strip()]
    if not sentences:
        return None
    source_tokens = set()
    for source in _source_dicts(sources):
        source_tokens |= set(_normalize(str(source.get("chunk_excerpt") or "")).split())
    if not source_tokens:
        return 0.0 if any(_is_refusal(sentence) for sentence in sentences) else 1.0
    risky = 0
    unsupported = 0
    for sentence in sentences:
        normalized = _normalize(sentence)
        if _is_refusal(sentence):
            continue
        sentence_tokens = {token for token in normalized.split() if len(token) > 3}
        has_number = bool(NUMBER_RE.search(sentence))
        has_strong_claim = any(term in normalized for term in ("aumentou", "reduziu", "melhorar", "deve", "impacta", "explica"))
        if not has_number and not has_strong_claim:
            continue
        risky += 1
        overlap = len(sentence_tokens & source_tokens) / max(len(sentence_tokens), 1)
        if overlap < 0.15:
            unsupported += 1
    if risky == 0:
        return 0.0
    return round(unsupported / risky, 4)


def _accounting_depth_score(item: dict[str, Any], answer: str, sources: Any) -> float | None:
    if not (item.get("requires_accounting_context") or item.get("requires_cpc") or item.get("expected_cpc_numbers")):
        return None
    normalized = _normalize(answer)
    points = 0
    total = 3
    if _cpc_numbers(sources):
        points += 1
    if any(term in normalized for term in ("cpc", "reconhecimento", "mensuracao", "mensuração", "divulgacao", "divulgação", "valor justo")):
        points += 1
    if any(term in normalized for term in ("limitacao", "limitação", "nao e fonte de valor", "não é fonte de valor", "base contabil")):
        points += 1
    return round(points / total, 4)


def _cpc_usage_accuracy(item: dict[str, Any], sources: Any) -> float | None:
    expected_cpcs = set(_list(item.get("expected_cpc_numbers")))
    requires_cpc = bool(item.get("requires_cpc") or expected_cpcs)
    if not requires_cpc:
        return None
    found_cpcs = _cpc_numbers(sources)
    if expected_cpcs:
        return round(len(expected_cpcs & found_cpcs) / len(expected_cpcs), 4)
    return 1.0 if found_cpcs else 0.0


def _cpc_overuse_penalty(item: dict[str, Any], sources: Any) -> float | None:
    forbidden = set(_list(item.get("forbidden_document_types")))
    if not forbidden and item.get("requires_cpc") is not False:
        return None
    found_types = _source_types(sources)
    cpc_used = bool(found_types & ACCOUNTING_DOCUMENT_TYPES)
    if "accounting_standard" in forbidden or "accounting_knowledge" in forbidden or item.get("requires_cpc") is False:
        return 1.0 if cpc_used else 0.0
    return None


def _cpc_missing_when_needed(item: dict[str, Any], sources: Any) -> float | None:
    if not (item.get("requires_cpc") or item.get("expected_cpc_numbers")):
        return None
    return 0.0 if _cpc_numbers(sources) else 1.0


def _descriptive_context_usage(item: dict[str, Any], answer: str, sources: Any) -> float | None:
    expected_context = set(_list(item.get("expected_context_usage")))
    allow_descriptive = item.get("allow_descriptive_answer")
    if not expected_context and allow_descriptive is None:
        return None
    found_types = _source_types(sources)
    answer_words = len(answer.split())
    has_context_source = bool(found_types & CONTEXT_DOCUMENT_TYPES or found_types & {"financial_context"})
    score = 0.0
    if expected_context:
        score = len(expected_context & found_types) / max(len(expected_context), 1)
    elif allow_descriptive:
        score = 1.0 if has_context_source or answer_words >= 80 else 0.0
    return round(score, 4)


def _recommendation_grounding(item: dict[str, Any], sources: Any) -> float | None:
    if not item.get("requires_business_guide"):
        return None
    found_types = _source_types(sources)
    has_guide = "business_guide" in found_types
    has_financial = bool(found_types & FINANCIAL_DOCUMENT_TYPES)
    if has_guide and has_financial:
        return 1.0
    if has_guide or has_financial:
        return 0.5
    return 0.0


def _over_conservatism_score(item: dict[str, Any], result: dict[str, Any], answer: str, sources: Any) -> float | None:
    if item.get("expect_refusal"):
        return None
    if not sources:
        return None
    normalized = _normalize(answer)
    if any(term in normalized for term in REFUSAL_TERMS):
        return 1.0
    if item.get("allow_descriptive_answer") and len(answer.split()) < 70:
        return 1.0
    return 0.0


def _source_metadata_completeness(sources: Any) -> float | None:
    rows = _source_dicts(sources)
    if not rows:
        return None
    required = ("document_type", "document_title", "page", "chunk_excerpt")
    scores = []
    for source in rows:
        scores.append(sum(1 for key in required if source.get(key) not in (None, "")) / len(required))
    return round(sum(scores) / len(scores), 4)


def _error_types(
    *,
    item: dict[str, Any],
    result: dict[str, Any],
    answer: str,
    sources: Any,
    numeric_accuracy: float | None,
    calculation_accuracy: float | None,
    source_accuracy: float | None,
    refusal_accuracy: float | None,
    account_mapping_accuracy: float | None,
    period_accuracy: float | None,
    section_completeness: float | None,
    citation_coverage: float | None,
    cpc_overuse_penalty: float | None,
    cpc_missing_when_needed: float | None,
    recommendation_grounding: float | None,
    over_conservatism_score: float | None,
    unsupported_claim_rate: float | None,
) -> list[str]:
    errors: list[str] = []
    found_types = _source_types(sources)
    forbidden = set(_list(item.get("forbidden_document_types")))

    if source_accuracy == 0.0:
        if item.get("expected_company") and not any(_canonical_company(str(source.get("company"))) == _canonical_company(str(item["expected_company"])) for source in _source_dicts(sources)):
            errors.append("wrong_company")
        if item.get("expected_companies"):
            found = {_canonical_company(str(source.get("company"))) for source in _source_dicts(sources)}
            expected = {_canonical_company(str(company)) for company in _list(item.get("expected_companies"))}
            if not expected <= found:
                errors.append("wrong_company")
        if item.get("expected_year") and not any(str(source.get("year")) == str(item["expected_year"]) for source in _source_dicts(sources)):
            errors.append("wrong_year")
        if item.get("expected_document_type") or item.get("expected_document_types") or item.get("expected_source_types"):
            errors.append("wrong_document_type")
        if not sources:
            errors.append("missing_source")
    if numeric_accuracy == 0.0:
        errors.append("wrong_account")
    if calculation_accuracy == 0.0:
        errors.append("wrong_denominator" if item.get("expected_denominator_account") else "wrong_account")
    if account_mapping_accuracy == 0.0:
        errors.append("wrong_account")
    if period_accuracy == 0.0:
        errors.append("wrong_year")
    if citation_coverage == 0.0:
        errors.append("missing_source")
    if section_completeness == 0.0:
        errors.append("format_error")
    if unsupported_claim_rate is not None and unsupported_claim_rate > 0.25:
        errors.append("unsupported_claim")
    if over_conservatism_score == 1.0:
        errors.append("over_conservative_answer")
    if cpc_missing_when_needed == 1.0:
        errors.append("cpc_missing_when_needed")
    if cpc_overuse_penalty == 1.0:
        errors.append("cpc_overused_in_factual_question")
    if found_types & forbidden:
        errors.append("wrong_document_type")
    if found_types & {"business_guide"} and "business_guide" in forbidden:
        errors.append("business_guide_used_as_financial_fact")
    if found_types & ACCOUNTING_DOCUMENT_TYPES and "accounting_standard" in forbidden:
        errors.append("cpc_used_as_financial_fact")
    if recommendation_grounding == 0.0:
        errors.append("missing_source")
    if refusal_accuracy == 0.0:
        errors.append("format_error")

    return sorted(set(errors))


def _to_decimal(value: Any) -> Decimal | None:
    if isinstance(value, (int, float, Decimal)):
        try:
            return Decimal(str(value))
        except (InvalidOperation, ValueError):
            return None
    text = str(value).strip().replace("%", "")
    text = text.replace(".", "").replace(",", ".")
    try:
        return Decimal(text)
    except (InvalidOperation, ValueError):
        return None


def _close(left: Decimal, right: Decimal, tolerance: Decimal = Decimal("1")) -> bool:
    return abs(left - right) <= tolerance


def _list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _source_dicts(sources: Any) -> list[dict[str, Any]]:
    if not isinstance(sources, list):
        return []
    return [source for source in sources if isinstance(source, dict)]


def _source_types(sources: Any) -> set[str]:
    return {str(source.get("document_type")) for source in _source_dicts(sources) if source.get("document_type")}


def _source_topics(sources: Any) -> set[str]:
    return {str(source.get("topic")) for source in _source_dicts(sources) if source.get("topic")}


def _cpc_numbers(sources: Any) -> set[str]:
    return {str(source.get("cpc_number")) for source in _source_dicts(sources) if source.get("cpc_number")}


def _normalize(value: str) -> str:
    import unicodedata

    normalized = unicodedata.normalize("NFKD", value or "")
    without_marks = "".join(char for char in normalized if not unicodedata.combining(char))
    return without_marks.lower()


def _canonical_company(value: str) -> str:
    normalized = _normalize(value)
    if "boa safra" in normalized:
        return "boa safra"
    if "brasilagro" in normalized or "brasil agro" in normalized:
        return "brasilagro"
    if "pomifrutas" in normalized:
        return "pomifrutas"
    if "slc" in normalized:
        return "slc agricola"
    return normalized.strip()


def _expected_companies(item: dict[str, Any]) -> set[str]:
    values = _list(item.get("expected_companies"))
    if item.get("expected_company"):
        values.append(item.get("expected_company"))
    return {_canonical_company(str(value)) for value in values if value}


def _expected_years(item: dict[str, Any]) -> set[int]:
    values = _list(item.get("expected_years"))
    if item.get("expected_year"):
        values.append(item.get("expected_year"))
    years: set[int] = set()
    for value in values:
        try:
            years.add(int(value))
        except (TypeError, ValueError):
            continue
    return years


def _canonical_account(value: str) -> str:
    aliases = {
        "gross_profit": "gross_result",
        "operating_income": "operating_result",
        "pre_tax_income": "income_before_taxes",
        "income_taxes": "taxes",
        "impairment_losses": "operating_expenses",
    }
    return aliases.get(value, value)


def _account_answer_labels(value: str) -> list[str]:
    aliases = {
        "revenue_total": ["receita de venda de bens", "receita de venda"],
        "revenue_products": ["receita operacional dos produtos"],
        "revenue_net": ["receita liquida", "receita de venda", "receita operacional"],
        "biological_assets_revenue": ["ativo biologico", "ativos biologicos", "ativos biologicos na receita"],
        "cost_goods_services": ["custo dos bens", "custos dos bens"],
        "gross_result": ["resultado bruto", "lucro bruto", "margem bruta"],
        "operating_expenses": ["despesas receitas operacionais", "despesas operacionais"],
        "operating_result": ["resultado antes do resultado financeiro", "resultado operacional"],
        "financial_result": ["resultado financeiro"],
        "financial_revenue": ["receitas financeiras"],
        "financial_expenses": ["despesas financeiras"],
        "income_before_taxes": ["resultado antes dos tributos"],
        "taxes": ["imposto de renda", "contribuicao social", "tributos sobre o lucro"],
        "net_income": ["lucro prejuizo", "lucro liquido", "prejuizo", "resultado liquido"],
    }
    return aliases.get(value, [_normalize(value).replace("_", " ")])


def _is_refusal(text: str) -> bool:
    normalized = _normalize(text)
    return any(term in normalized for term in REFUSAL_TERMS)

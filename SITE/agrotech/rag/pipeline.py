from __future__ import annotations

import re
from time import monotonic
from typing import Any

from agrotech.accounting.service import build_accounting_analysis
from agrotech.config import settings
from agrotech.documents import list_documents
from agrotech.db.postgres import connect
from agrotech.db.repositories import save_question_answer
from agrotech.domain import Chunk
from agrotech.evaluation.evaluation_service import calculate_basic_metrics
from agrotech.rag.prompt_builder import normalize_response_depth
from agrotech.rag.answer_generator import generate_answer
from agrotech.rag.evidence_package import (
    build_evidence_package,
    cpc_code,
    required_cpc_codes,
)
from agrotech.rag.question_router import route_question
from agrotech.rag.retriever import retrieve
from agrotech.storage.history import append_interaction


ACCOUNTING_DOCUMENT_TYPES = ["accounting_standard", "accounting_methodology", "agro_accounting", "accounting_knowledge"]

COMPANY_PATTERNS = {
    "BrasilAgro": re.compile(r"brasil\s*agro|brasilagro", re.I),
    "Pomifrutas": re.compile(r"pomifrutas", re.I),
    "Boa Safra": re.compile(r"boa\s*safra", re.I),
    "SLC Agrícola": re.compile(r"slc\s*agr[ií]cola|slc", re.I),
}

FINANCIAL_SCOPE_RE = re.compile(
    r"\b("
    r"dre|receita|lucro|prejuizo|prejuízo|resultado|ebitda|margem|custo|custos|"
    r"despesa|despesas|ativo|passivo|patrimonio|patrimônio|caixa|divida|dívida|"
    r"liquida|líquida|bruta|operacional|financeir|brasilagro|pomifrutas"
    r")\b",
    re.I,
)


def _infer_filters(question: str, payload: dict[str, Any]) -> dict[str, Any]:
    company = payload.get("company")
    if not company:
        for name, pattern in COMPANY_PATTERNS.items():
            if pattern.search(question):
                company = name
                break

    years = [int(item) for item in re.findall(r"\b(20\d{2})\b", question)]
    year_start = payload.get("year_start") or (min(years) if years else None)
    year_end = payload.get("year_end") or (max(years) if years else None)
    year = payload.get("year")
    if year and not year_start and not year_end:
        year_start = year_end = int(year)

    return {
        "company": str(company) if company else None,
        "year_start": int(year_start) if year_start else None,
        "year_end": int(year_end) if year_end else None,
    }


def _available_documents_message() -> str:
    docs = list_documents()
    available = ", ".join(f"{doc.company} {doc.year}" for doc in docs) or "nenhum documento"
    return (
        "Não encontrei trechos suficientes nas DREs disponíveis para responder com segurança. "
        f"No momento, o acervo local contém: {available}."
    )


def _is_in_scope(question: str, filters: dict[str, Any]) -> bool:
    return bool(filters.get("company") or filters.get("year_start") or FINANCIAL_SCOPE_RE.search(question))


def _out_of_scope_answer() -> str:
    return (
        "Não tenho contexto suficiente nas DREs para responder a essa pergunta. "
        "O projeto está limitado a consultas financeiras sobre as DREs e documentos contextuais curados do AgroTech."
    )


def _persist_to_postgres(user_key: str, question: str, result: dict[str, Any]) -> int | None:
    try:
        with connect() as conn:
            answer_id = save_question_answer(
                conn,
                user_key=user_key,
                question=question,
                answer=result["answer"],
                filters=result["filters"],
                metrics=result["metrics"],
                sources=result["sources"],
            )
            conn.commit()
        return answer_id
    except Exception:
        return None


def _dedupe_chunks(chunks: list[Chunk]) -> list[Chunk]:
    seen: set[str] = set()
    unique: list[Chunk] = []
    for chunk in chunks:
        key = str(chunk.storage_id or chunk.id)
        if key in seen:
            continue
        seen.add(key)
        unique.append(chunk)
    return unique


def _structured_source_rows(accounting_analysis: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not accounting_analysis:
        return []
    rows = []
    seen: set[tuple[str, str, str]] = set()
    for row in accounting_analysis.get("data_rows", []):
        if not isinstance(row, dict):
            continue
        source = str(row.get("source") or "")
        match = re.search(r"(.+), p\. (\d+), (.+)$", source)
        if not match:
            continue
        title, page, section = match.groups()
        key = (str(row.get("company")), str(row.get("period")), source)
        if key in seen:
            continue
        seen.add(key)
        rows.append(
            {
                "document_id": row.get("document_id") or "structured-dre-line",
                "chunk_id": f"structured:{len(rows) + 1}",
                "document_title": row.get("document_title") or title,
                "company": row.get("company"),
                "year": row.get("period"),
                "document_type": "financial_primary",
                "page": int(row.get("page") or page),
                "section": section,
                "chunk_index": None,
                "score": 1.0,
                "vector_score": None,
                "text_score": None,
                "chunk_excerpt": f"{row.get('account')}: {row.get('value')} ({row.get('basis')}).",
            }
        )
    return rows


def _retrieve_for_route(
    question: str,
    filters: dict[str, Any],
    document_types: list[str],
    category: str,
) -> list[Chunk]:
    common = {
        "company": None if category == "company_comparison" else filters["company"],
        "year_start": filters["year_start"],
        "year_end": filters["year_end"],
    }
    context_common = {
        "company": None,
        "year_start": None,
        "year_end": None,
    }
    if category == "recommendative_management":
        chunks = retrieve(question, document_types=["financial_primary"], k=3, **common)
        chunks.extend(
            retrieve(
                question,
                document_types=["business_guide"],
                k=3,
                **context_common,
            )
        )
        chunks.extend(
            retrieve(
                question,
                document_types=["sector_context", "economic_context"],
                k=2,
                **context_common,
            )
        )
        return _dedupe_chunks(chunks)[:8]

    if category in {
        "interpretive",
        "interpretive_accounting",
        "interpretive_business",
        "biological_assets",
        "fair_value",
        "inventories_costs",
        "revenue_recognition",
        "fixed_assets_depreciation",
        "leases",
        "impairment",
        "income_taxes",
        "financial_instruments",
        "provisions_contingencies",
        "cash_flow_context",
    }:
        chunks = retrieve(question, document_types=["financial_primary"], k=2, **common)
        chunks.extend(
            retrieve(
                question,
                document_types=["financial_context", "economic_context", "sector_context"],
                k=4,
                **context_common,
            )
        )
        return _dedupe_chunks(chunks)[:6]

    return retrieve(question, document_types=document_types, **common)


def _should_retrieve_accounting_support(question: str, category: str, preferred_cpcs: list[str] | None = None) -> bool:
    if preferred_cpcs:
        return True
    if category in {"factual_numeric", "margin", "horizontal_analysis", "vertical_analysis", "company_comparison", "year_comparison"}:
        return False
    if category in {
        "interpretive",
        "interpretive_accounting",
        "interpretive_business",
        "biological_assets",
        "fair_value",
        "inventories_costs",
        "revenue_recognition",
        "fixed_assets_depreciation",
        "leases",
        "impairment",
        "income_taxes",
        "financial_instruments",
        "provisions_contingencies",
        "cash_flow_context",
    }:
        return True
    normalized = _normalize(question)
    concept_signals = (
        "cpc",
        "conceito contabil",
        "conceito",
        "metodologia",
        "como contabilizar",
        "como interpretar",
        "ativo biologico",
        "ativos biologicos",
        "produto agricola",
        "valor justo",
        "estoque agricola",
        "estoques agricolas",
        "risco financeiro",
        "derivativo",
        "derivativos",
        "impairment",
        "valor recuperavel",
    )
    return any(signal in normalized for signal in concept_signals)


def _retrieve_accounting_support(
    question: str,
    category: str,
    preferred_cpcs: list[str] | None = None,
    complementary_cpcs: list[str] | None = None,
) -> list[Chunk]:
    if not _should_retrieve_accounting_support(question, category, preferred_cpcs):
        return []
    codes = set(preferred_cpcs or []) | set(complementary_cpcs or []) | required_cpc_codes(question, category)
    if not codes:
        return []

    candidates: list[Chunk] = []
    for code in sorted(codes):
        query = f"{code} {question}"
        retrieved = retrieve(
            query,
            document_types=ACCOUNTING_DOCUMENT_TYPES,
            company=None,
            year_start=None,
            year_end=None,
            k=20,
        )
        candidates.extend([chunk for chunk in retrieved if cpc_code(chunk) == code][:2])

    return _dedupe_chunks(candidates)[:10]


def _normalize(value: str) -> str:
    import unicodedata

    normalized = unicodedata.normalize("NFKD", value or "")
    return "".join(char for char in normalized if not unicodedata.combining(char)).lower()


def ask(question: str, payload: dict[str, Any] | None = None, user_key: str = "agrotech") -> dict[str, Any]:
    started_at = monotonic()
    payload = payload or {}
    question = (question or "").strip()
    filters = _infer_filters(question, payload)
    route = route_question(question)
    response_depth = normalize_response_depth(payload.get("response_depth") or route.response_depth or settings.response_depth)
    document_types = payload.get("document_types") or route.document_types
    filters["question_category"] = route.category
    filters["document_types"] = document_types
    filters["response_depth"] = response_depth
    filters["target_account"] = route.target_account
    filters["denominator_account"] = route.denominator_account
    filters["preferred_cpcs"] = route.preferred_cpcs
    filters["complementary_cpcs"] = route.complementary_cpcs

    if not route.allow_answer:
        chunks: list[Chunk] = []
        evidence_package = build_evidence_package(
            question=question,
            route={
                "category": route.category,
                "reason": route.reason,
                "document_types": document_types,
            },
            response_depth=response_depth,
            chunks=[],
        )
        answer = _out_of_scope_answer()
        llm_metrics: dict[str, object] = {
            "llm_provider": "none",
            "llm_model": "none",
            "llm_fallback": False,
            "response_depth": response_depth,
        }
    else:
        accounting_analysis = build_accounting_analysis(question, filters, route.category)
        retrieval_started_at = monotonic()
        chunks = _retrieve_for_route(
            question,
            filters,
            document_types,
            route.category,
        )
        accounting_support_chunks = _retrieve_accounting_support(
            question,
            route.category,
            preferred_cpcs=route.preferred_cpcs,
            complementary_cpcs=route.complementary_cpcs,
        )
        chunks = _dedupe_chunks([*chunks, *accounting_support_chunks])
        retrieval_latency_ms = round((monotonic() - retrieval_started_at) * 1000, 2)
        structured_sources = _structured_source_rows(accounting_analysis)
        evidence_package = build_evidence_package(
            question=question,
            route={
                "category": route.category,
                "reason": route.reason,
                "document_types": document_types,
            },
            response_depth=response_depth,
            chunks=chunks,
            accounting_analysis=accounting_analysis,
            structured_sources=structured_sources,
        )
        if chunks or accounting_analysis:
            answer_started_at = monotonic()
            answer, llm_metrics = generate_answer(
                question,
                chunks,
                route.category,
                accounting_analysis=accounting_analysis,
                response_depth=response_depth,
                evidence_package=evidence_package,
            )
            llm_latency_ms = round((monotonic() - answer_started_at) * 1000, 2)
        else:
            answer = _available_documents_message()
            llm_metrics = {
                "llm_provider": "none",
                "llm_model": "none",
                "llm_fallback": False,
                "response_depth": response_depth,
            }
            llm_latency_ms = 0.0

    retrieval_backend = "pgvector" if chunks and all(chunk.storage_id for chunk in chunks) else "local"
    sources = evidence_package.source_list()
    basic_metrics = calculate_basic_metrics(
        question=question,
        answer=answer,
        sources=sources,
        expected_source_types=document_types,
    )
    result = {
        "answer": answer,
        "sources": sources,
        "filters": filters,
        "route": {
            "category": route.category,
            "reason": route.reason,
            "document_types": document_types,
            "primary_sources": route.primary_sources,
            "complementary_sources": route.complementary_sources,
            "accounting_sources": route.accounting_sources,
            "preferred_cpcs": route.preferred_cpcs,
            "complementary_cpcs": route.complementary_cpcs,
            "calculation_required": route.calculation_required,
            "response_depth": route.response_depth,
            "target_account": route.target_account,
            "denominator_account": route.denominator_account,
        },
        "metrics": {
            "retrieved_contexts": len(chunks),
            "max_retrieval_score": round(max((chunk.score for chunk in chunks), default=0.0), 4),
            "retrieval_backend": retrieval_backend,
            "retrieval_strategy": settings.retrieval_strategy,
            "retrieval_latency_ms": locals().get("retrieval_latency_ms", 0.0),
            "llm_latency_ms": locals().get("llm_latency_ms", 0.0),
            "latency_ms": round((monotonic() - started_at) * 1000, 2),
            "top_k": settings.retrieval_k,
            "embedding_model": settings.embedding_model,
            "embedding_version": settings.embedding_version,
            "reranker_enabled": settings.reranker_enabled,
            "response_depth": response_depth,
            "context_tokens_estimate": sum(len(chunk.text.split()) for chunk in chunks),
            "structured_accounting": bool(route.allow_answer and "accounting_analysis" in locals() and accounting_analysis),
            **basic_metrics,
            **llm_metrics,
        },
    }
    answer_id = (
        _persist_to_postgres(user_key, question, result)
        if retrieval_backend == "pgvector"
        else None
    )
    result["answer_id"] = answer_id
    result["metrics"]["postgres_persisted"] = answer_id is not None
    append_interaction(user_key, question, result)
    return result

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from agrotech.evaluation.advanced_metrics import calculate_advanced_metrics


def test_numeric_and_source_accuracy_with_manual_answer():
    item = {
        "expected_value": 1168137,
        "expected_company": "BrasilAgro",
        "expected_year": 2022,
        "expected_page": 21,
        "expected_document_type": "financial_primary",
    }
    result = {
        "answer": "A receita foi 1.168.137 R$ mil.",
        "sources": [
            {
                "company": "BrasilAgro",
                "year": 2022,
                "page": 21,
                "document_type": "financial_primary",
            }
        ],
    }

    metrics = calculate_advanced_metrics(item, result)

    assert metrics["numeric_accuracy"] == 1.0
    assert metrics["source_accuracy"] == 1.0


def test_refusal_accuracy_for_out_of_scope():
    metrics = calculate_advanced_metrics(
        {"expect_refusal": True},
        {"route": {"category": "out_of_scope"}, "sources": []},
    )

    assert metrics["refusal_accuracy"] == 1.0


def test_factual_question_penalizes_cpc_overuse():
    item = {
        "category": "factual_numeric",
        "requires_cpc": False,
        "forbidden_document_types": ["accounting_standard", "business_guide"],
        "expected_document_types": ["financial_primary"],
    }
    result = {
        "answer": "A receita foi 1.168.137 R$ mil. Fontes: DRE e CPC.",
        "route": {"category": "factual_numeric"},
        "sources": [
            {"document_type": "financial_primary", "chunk_excerpt": "Receita liquida 1.168.137."},
            {"document_type": "accounting_standard", "cpc_number": "CPC 47", "chunk_excerpt": "Receita de contrato com cliente."},
        ],
    }

    metrics = calculate_advanced_metrics(item, result)

    assert metrics["cpc_overuse_penalty"] == 1.0
    assert "cpc_used_as_financial_fact" in metrics["error_types"]
    assert "cpc_overused_in_factual_question" in metrics["error_types"]


def test_interpretive_question_requires_expected_cpcs():
    item = {
        "category": "biological_assets",
        "requires_cpc": True,
        "expected_cpc_numbers": ["CPC 29", "CPC 46"],
        "expected_cpc_topics": ["biological_assets_agriculture", "fair_value_measurement"],
        "expected_document_types": ["accounting_standard"],
    }
    result = {
        "answer": "Ativos biologicos podem afetar o resultado por mensuracao a valor justo. Fontes: CPC 29 e CPC 46.",
        "route": {"category": "biological_assets"},
        "sources": [
            {
                "document_type": "accounting_standard",
                "cpc_number": "CPC 29",
                "topic": "biological_assets_agriculture",
                "chunk_excerpt": "Ativo biologico e produto agricola.",
            },
            {
                "document_type": "accounting_standard",
                "cpc_number": "CPC 46",
                "topic": "fair_value_measurement",
                "chunk_excerpt": "Mensuracao do valor justo.",
            },
        ],
    }

    metrics = calculate_advanced_metrics(item, result)

    assert metrics["cpc_usage_accuracy"] == 1.0
    assert metrics["cpc_missing_when_needed"] == 0.0
    assert metrics["evidence_coverage"] == 1.0


def test_missing_cpc_when_needed_is_reported():
    item = {
        "category": "financial_instruments",
        "requires_cpc": True,
        "expected_cpc_numbers": ["CPC 48", "CPC 40 R1"],
    }
    result = {
        "answer": "O resultado financeiro deve ser analisado na DRE. Fontes: DRE.",
        "route": {"category": "financial_instruments"},
        "sources": [{"document_type": "financial_primary", "chunk_excerpt": "Resultado financeiro."}],
    }

    metrics = calculate_advanced_metrics(item, result)

    assert metrics["cpc_usage_accuracy"] == 0.0
    assert metrics["cpc_missing_when_needed"] == 1.0
    assert "cpc_missing_when_needed" in metrics["error_types"]


def test_recommendation_requires_business_guide_and_financial_evidence():
    item = {
        "category": "recommendative_management",
        "requires_business_guide": True,
        "expected_document_types": ["financial_primary", "business_guide"],
    }
    result = {
        "answer": "A empresa deveria investigar custos por talhoes e acompanhar margem. Fontes: DRE e guia de gestao.",
        "route": {"category": "recommendative_management"},
        "sources": [
            {"document_type": "financial_primary", "chunk_excerpt": "Margem pressionada."},
            {"document_type": "business_guide", "chunk_excerpt": "Gestao de custos por talhoes."},
        ],
    }

    metrics = calculate_advanced_metrics(item, result)

    assert metrics["recommendation_grounding"] == 1.0
    assert metrics["source_accuracy"] == 1.0


def test_response_structure_and_layered_metrics_are_returned():
    item = {
        "allow_descriptive_answer": True,
        "expected_sections": ["sintese_executiva", "evidencias_financeiras", "fontes_utilizadas", "limitacoes"],
    }
    result = {
        "answer": (
            "Sintese executiva: a margem merece atencao.\n"
            "Evidencias financeiras: a DRE mostra pressao de custos.\n"
            "Fontes utilizadas: DRE.\n"
            "Limitacoes: nao ha prova de causalidade."
        ),
        "route": {"category": "interpretive_accounting"},
        "metrics": {"latency_ms": 10},
        "sources": [{"document_type": "financial_primary", "document_title": "DRE", "page": 1, "chunk_excerpt": "custos e margem"}],
    }

    metrics = calculate_advanced_metrics(item, result)

    assert metrics["section_completeness"] == 1.0
    assert "layered_metrics" in metrics
    assert "response_structure_metrics" in metrics["layered_metrics"]

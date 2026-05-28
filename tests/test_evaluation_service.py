import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from agrotech.evaluation.evaluation_service import calculate_basic_metrics


def test_basic_metrics_are_bounded():
    metrics = calculate_basic_metrics(
        question="receita brasilagro",
        answer="A receita da BrasilAgro aparece na fonte.",
        sources=[
            {
                "chunk_excerpt": "Receita da BrasilAgro em demonstracao financeira.",
                "document_type": "financial_primary",
            }
        ],
        expected_terms=["receita", "brasilagro"],
        expected_source_types=["financial_primary"],
    )

    assert 0 <= metrics["faithfulness"] <= 1
    assert 0 <= metrics["answer_relevancy"] <= 1
    assert metrics["context_precision"] == 1
    assert metrics["context_recall"] == 1

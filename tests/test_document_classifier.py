import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from agrotech.ingestion.document_classifier import classify_document, validate_document_type


def test_classify_explicit_document_type():
    rule = classify_document("guia.md", "business_guide")

    assert rule.document_type == "business_guide"
    assert rule.can_answer_user


def test_evaluation_only_is_not_retrievable():
    rule = classify_document("questions.json", "evaluation_only")

    assert rule.document_type == "evaluation_only"
    assert not rule.can_answer_user


def test_accounting_knowledge_is_retrievable_context():
    rule = classify_document("manual_contabil.md", "accounting_knowledge")

    assert rule.document_type == "accounting_knowledge"
    assert rule.can_answer_user


def test_cpc_is_classified_as_accounting_standard():
    rule = classify_document("CPC_29_Ativo_Biologico_Produto_Agricola.pdf")

    assert rule.document_type == "accounting_standard"
    assert rule.can_answer_user


def test_invalid_document_type_fails():
    with pytest.raises(ValueError):
        validate_document_type("unknown")

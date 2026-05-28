import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from agrotech.rag.question_router import route_question
from agrotech.rag.retriever import retrieve


def test_retriever_applies_company_year_and_type_filters():
    chunks = retrieve(
        "Qual foi a receita liquida da BrasilAgro em 2022?",
        company="BrasilAgro",
        year_start=2022,
        year_end=2022,
        document_types=["financial_primary"],
        k=3,
    )

    assert chunks
    assert all(chunk.company == "BrasilAgro" for chunk in chunks)
    assert all(chunk.year == 2022 for chunk in chunks)
    assert all(chunk.document_type == "financial_primary" for chunk in chunks)
    assert all(chunk.score > 0 for chunk in chunks)


def test_out_of_scope_question_is_blocked_before_retrieval():
    route = route_question("Pergunta fora do escopo sobre futebol.")

    assert route.category == "out_of_scope"
    assert not route.allow_answer

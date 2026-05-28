import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

import agrotech.rag.pipeline as pipeline
from agrotech.domain import Chunk


def test_ask_returns_sources(monkeypatch):
    chunk = Chunk(
        id="c1",
        document_id="brasilagro-2022",
        title="DRE BrasilAgro 2022",
        company="BrasilAgro",
        year=2022,
        document_type="dre",
        page=12,
        chunk_index=0,
        text="Receita liquida cresceu no periodo analisado.",
        score=0.9,
    )

    monkeypatch.setattr(pipeline, "retrieve", lambda *args, **kwargs: [chunk])
    monkeypatch.setattr(pipeline, "append_interaction", lambda *args, **kwargs: None)
    monkeypatch.setattr(pipeline, "_persist_to_postgres", lambda *args, **kwargs: False)

    result = pipeline.ask("Fale da receita liquida da BrasilAgro em 2022")

    assert "answer" in result
    assert result["sources"][0]["document_title"] == "DRE BrasilAgro 2022"
    assert result["metrics"]["retrieved_contexts"] == 1
    assert result["metrics"]["response_depth"] == "concise"


def test_ask_rejects_out_of_scope_question(monkeypatch):
    monkeypatch.setattr(pipeline, "retrieve", lambda *args, **kwargs: [])
    monkeypatch.setattr(pipeline, "append_interaction", lambda *args, **kwargs: None)
    monkeypatch.setattr(pipeline, "_persist_to_postgres", lambda *args, **kwargs: False)

    result = pipeline.ask("Qual e a previsao do tempo em Sao Paulo?")

    assert result["sources"] == []
    assert "limitado a consultas financeiras" in result["answer"]


def test_ask_uses_structured_accounting_when_available(monkeypatch):
    chunk = Chunk(
        id="c1",
        document_id="brasilagro-2022",
        title="DRE BrasilAgro 2022",
        company="BrasilAgro",
        year=2022,
        document_type="financial_primary",
        page=21,
        chunk_index=0,
        text="DFs Consolidadas / Demonstração do Resultado Receita Líquida Lucro/Prejuízo do Período.",
        score=0.9,
    )
    analysis = {
        "status": "ok",
        "category": "margin",
        "direct_answer": "A margem calculada usa Lucro/prejuizo do periodo dividido por Receita liquida.",
        "data_rows": [
            {
                "company": "BrasilAgro",
                "period": 2022,
                "account": "Receita Líquida",
                "value": "710.425 R$ mil",
                "basis": "Consolidado",
                "source": "DRE BrasilAgro 2022, p. 21, Consolidado",
            }
        ],
        "calculations": [
            {
                "label": "Lucro/prejuizo / Receita liquida (2022)",
                "value": "73,21%",
                "formula": "520.100 / 710.425 x 100",
                "source": "DRE BrasilAgro 2022, p. 21, Consolidado",
            }
        ],
        "limitations": [],
    }

    monkeypatch.setattr(pipeline, "retrieve", lambda *args, **kwargs: [chunk])
    monkeypatch.setattr(pipeline, "build_accounting_analysis", lambda *args, **kwargs: analysis)
    monkeypatch.setattr(pipeline, "append_interaction", lambda *args, **kwargs: None)
    monkeypatch.setattr(pipeline, "_persist_to_postgres", lambda *args, **kwargs: False)

    result = pipeline.ask("Qual foi a margem liquida da BrasilAgro em 2022?")

    assert result["route"]["category"] == "margin"
    assert result["metrics"]["structured_accounting"] is True
    assert "### Calculos e indicadores" in result["answer"]


def test_ask_accepts_concise_response_depth(monkeypatch):
    chunk = Chunk(
        id="c1",
        document_id="brasilagro-2022",
        title="DRE BrasilAgro 2022",
        company="BrasilAgro",
        year=2022,
        document_type="financial_primary",
        page=21,
        chunk_index=0,
        text="Receita liquida 1.168.137.",
        score=0.9,
    )

    monkeypatch.setattr(pipeline, "retrieve", lambda *args, **kwargs: [chunk])
    monkeypatch.setattr(pipeline, "build_accounting_analysis", lambda *args, **kwargs: None)
    monkeypatch.setattr(pipeline, "append_interaction", lambda *args, **kwargs: None)
    monkeypatch.setattr(pipeline, "_persist_to_postgres", lambda *args, **kwargs: False)

    result = pipeline.ask(
        "Qual foi a receita liquida da BrasilAgro em 2022?",
        {"response_depth": "concise"},
    )

    assert result["metrics"]["response_depth"] == "concise"
    assert "### Resposta" in result["answer"]


def test_interpretive_question_adds_targeted_cpc_support(monkeypatch):
    dre = Chunk(
        id="dre-1",
        document_id="brasilagro-2022",
        title="DRE BrasilAgro 2022",
        company="BrasilAgro",
        year=2022,
        document_type="financial_primary",
        page=21,
        chunk_index=0,
        text="Relatorio da administracao menciona safra, custos e ativo biologico.",
        score=0.9,
    )
    cpc = Chunk(
        id="cpc-29",
        document_id="cpc-29",
        title="CPC 29 - Ativo Biologico e Produto Agricola",
        company="Comite de Pronunciamentos Contabeis",
        year=2024,
        document_type="accounting_knowledge",
        page=7,
        chunk_index=0,
        text="CPC 29 orienta ativo biologico e produto agricola.",
        score=0.8,
    )

    def fake_retrieve(*args, **kwargs):
        document_types = kwargs.get("document_types") or []
        if "accounting_standard" in document_types or "accounting_knowledge" in document_types:
            return [cpc]
        return [dre]

    monkeypatch.setattr(pipeline, "retrieve", fake_retrieve)
    monkeypatch.setattr(pipeline, "build_accounting_analysis", lambda *args, **kwargs: None)
    monkeypatch.setattr(pipeline, "append_interaction", lambda *args, **kwargs: None)
    monkeypatch.setattr(pipeline, "_persist_to_postgres", lambda *args, **kwargs: False)

    result = pipeline.ask("Como interpretar ativo biologico da BrasilAgro em 2022?")

    assert any(source["document_type"] == "accounting_knowledge" for source in result["sources"])
    assert "CPC 29" in result["answer"]


def test_factual_numeric_question_does_not_add_cpc_by_default(monkeypatch):
    dre = Chunk(
        id="dre-1",
        document_id="brasilagro-2022",
        title="DRE BrasilAgro 2022",
        company="BrasilAgro",
        year=2022,
        document_type="financial_primary",
        page=21,
        chunk_index=0,
        text="DFs Consolidadas / Demonstracao do Resultado Codigo da conta Receita liquida 1.000.",
        score=0.9,
    )
    calls = []

    def fake_retrieve(*args, **kwargs):
        calls.append(kwargs.get("document_types"))
        return [dre]

    monkeypatch.setattr(pipeline, "retrieve", fake_retrieve)
    monkeypatch.setattr(pipeline, "build_accounting_analysis", lambda *args, **kwargs: None)
    monkeypatch.setattr(pipeline, "append_interaction", lambda *args, **kwargs: None)
    monkeypatch.setattr(pipeline, "_persist_to_postgres", lambda *args, **kwargs: False)

    result = pipeline.ask("Qual foi a receita liquida da BrasilAgro em 2022?")

    assert result["route"]["category"] == "factual_numeric"
    assert all("accounting_standard" not in (call or []) for call in calls)
    assert all("accounting_knowledge" not in (call or []) for call in calls)

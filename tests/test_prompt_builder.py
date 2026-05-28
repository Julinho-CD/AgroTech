import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from agrotech.domain import Chunk
from agrotech.rag.evidence_package import build_evidence_package
from agrotech.rag.prompt_builder import build_prompt, normalize_response_depth


def test_prompt_builder_includes_grounding_rules_and_sources():
    chunk = Chunk(
        id="c1",
        document_id="brasilagro-2022",
        title="DRE BrasilAgro 2022",
        company="BrasilAgro",
        year=2022,
        document_type="dre",
        page=7,
        chunk_index=0,
        text="Receita liquida de exemplo.",
    )

    prompt = build_prompt("Qual foi a receita liquida?", [chunk])

    assert "Responda apenas com base nos trechos fornecidos" in prompt
    assert "Modo de resposta: analytical" in prompt
    assert "BrasilAgro" in prompt
    assert "Pagina: 7" in prompt


def test_prompt_builder_accepts_response_depth_and_category_template():
    chunk = Chunk(
        id="c1",
        document_id="guia",
        title="Guia de gestao",
        company="AgroTech",
        year=2024,
        document_type="business_guide",
        page=2,
        chunk_index=0,
        text="Gestao de custos deve apoiar investigacoes sobre margem e rentabilidade.",
    )

    prompt = build_prompt(
        "Como melhorar custos?",
        [chunk],
        category="recommendative",
        response_depth="recommendative",
    )

    assert "Modo de resposta: recommendative" in prompt
    assert "Fundamente recomendacoes exploratorias" in prompt
    assert "guias de gestao" in prompt


def test_invalid_response_depth_falls_back_to_analytical():
    assert normalize_response_depth("detalhado-demais") == "analytical"


def test_prompt_builder_uses_evidence_package_sections():
    dre = Chunk(
        id="dre-1",
        document_id="brasilagro-2022",
        title="DRE BrasilAgro 2022",
        company="BrasilAgro",
        year=2022,
        document_type="financial_primary",
        page=12,
        chunk_index=0,
        text="DFs Consolidadas / Demonstracao do Resultado Codigo da conta Receita liquida 1.000.",
    )
    cpc = Chunk(
        id="cpc-29",
        document_id="cpc-29",
        title="CPC 29 - Ativo Biologico e Produto Agricola",
        company="Comite de Pronunciamentos Contabeis",
        year=2024,
        document_type="accounting_knowledge",
        page=4,
        chunk_index=0,
        text="CPC 29 orienta ativo biologico e produto agricola.",
    )
    guide = Chunk(
        id="guide-1",
        document_id="guide",
        title="Gestao de custos",
        company="Guias de Gestao",
        year=2024,
        document_type="business_guide",
        page=2,
        chunk_index=0,
        text="Gestao de custos rurais apoia investigacao de rentabilidade.",
    )
    package = build_evidence_package(
        question="Como interpretar ativo biologico e melhorar custos?",
        route={"category": "interpretive"},
        response_depth="analytical",
        chunks=[dre, cpc, guide],
        accounting_analysis={
            "data_rows": [{"account": "Receita liquida", "value": "R$ 1.000 mil"}],
            "calculations": [{"label": "Margem", "value": "10%"}],
            "limitations": [],
        },
    )

    prompt = build_prompt(
        "Como interpretar ativo biologico e melhorar custos?",
        [dre, cpc, guide],
        category="interpretive",
        evidence_package=package,
    )

    assert "Dados financeiros estruturados" in prompt
    assert "CPCs essenciais e normas contabeis" in prompt
    assert "Contabilidade agro" in prompt
    assert "Guias de gestao" in prompt

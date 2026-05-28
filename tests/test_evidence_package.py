import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from agrotech.domain import Chunk
from agrotech.rag.evidence_package import (
    build_evidence_package,
    cpc_code_from_text,
    required_cpc_codes,
)


def _chunk(
    document_type: str,
    text: str,
    *,
    title: str = "Fonte",
    page: int = 1,
) -> Chunk:
    return Chunk(
        id=f"{document_type}-{page}",
        document_id=f"doc-{document_type}",
        title=title,
        company="BrasilAgro" if document_type.startswith("financial") else "AgroTech",
        year=2022,
        document_type=document_type,
        page=page,
        chunk_index=page,
        text=text,
        score=0.9,
    )


def test_factual_package_keeps_financial_evidence_as_primary_source():
    dre = _chunk(
        "financial_primary",
        "DFs Consolidadas / Demonstracao do Resultado Codigo da conta Receita liquida 1.000.",
        title="DRE BrasilAgro 2022",
    )

    package = build_evidence_package(
        question="Qual foi a receita liquida?",
        route={"category": "factual_numeric"},
        response_depth="analytical",
        chunks=[dre],
    )

    assert package.financial_evidence_chunks == [dre]
    assert not package.accounting_standard_chunks
    assert package.source_list()[0]["document_type"] == "financial_primary"


def test_interpretive_package_separates_cpc_and_company_narrative():
    narrative = _chunk(
        "financial_context",
        "A companhia explica riscos de safra, produtividade e efeitos sobre margem.",
        title="Relatorio da Administracao",
    )
    cpc = _chunk(
        "accounting_knowledge",
        "CPC 29 trata de ativo biologico e produto agricola no agronegocio.",
        title="CPC 29 - Ativo Biologico e Produto Agricola",
    )

    package = build_evidence_package(
        question="Como interpretar ativo biologico?",
        route={"category": "interpretive"},
        response_depth="analytical",
        chunks=[narrative, cpc],
    )

    assert package.company_narrative_chunks == [narrative]
    assert cpc in package.accounting_standard_chunks
    assert cpc in package.agro_accounting_chunks
    assert "CPCs foram classificados" in package.warnings[0]


def test_recommendative_package_uses_business_guides_only_as_guidance():
    guide = _chunk(
        "business_guide",
        "Guia de gestao de custos rurais para apoiar investigacoes de rentabilidade.",
        title="Gestao de custos para empresas rurais",
    )

    package = build_evidence_package(
        question="O que a empresa deveria investigar para melhorar margem?",
        route={"category": "recommendative"},
        response_depth="recommendative",
        chunks=[guide],
    )

    assert package.business_guidance_chunks == [guide]
    assert not package.financial_evidence_chunks
    assert any("Guias de gestao" in warning for warning in package.warnings)


def test_required_cpc_codes_cover_agro_and_financial_instruments_questions():
    agro_codes = required_cpc_codes("Como avaliar valor justo de ativo biologico e estoques?", "interpretive")
    financial_codes = required_cpc_codes("Como interpretar resultado financeiro, divida e derivativos?", "interpretive")

    assert {"CPC 29", "CPC 46", "CPC 16 R1"}.issubset(agro_codes)
    assert {"CPC 48", "CPC 40 R1"}.issubset(financial_codes)


def test_cpc_code_from_text_reads_revisions_and_plain_codes():
    assert cpc_code_from_text("CPC_16_R1_Estoques.pdf") == "CPC 16 R1"
    assert cpc_code_from_text("CPC 29 - Ativo Biologico") == "CPC 29"

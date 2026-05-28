from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Any

from agrotech.domain import Chunk, DocumentMetadata
from agrotech.ingestion.chunker import chunk_text


ACCOUNTING_KNOWLEDGE_VERSION = "selected_cpc_package_v1"
ACCOUNTING_SOURCE = "Comite de Pronunciamentos Contabeis"
ACCOUNTING_SOURCE_SCOPE = "external"


CPC_REGISTRY: dict[str, dict[str, str]] = {
    "CPC_00_R2_Estrutura_Conceitual.pdf": {
        "cpc_number": "CPC 00 R2",
        "cpc_title": "Estrutura Conceitual",
        "topic": "conceptual_framework",
        "accounting_priority": "essential",
    },
    "CPC_26_R1_Apresentacao_Demonstracoes_Contabeis.pdf": {
        "cpc_number": "CPC 26 R1",
        "cpc_title": "Apresentacao das Demonstracoes Contabeis",
        "topic": "financial_statement_presentation",
        "accounting_priority": "essential",
    },
    "CPC_29_Ativo_Biologico_Produto_Agricola.pdf": {
        "cpc_number": "CPC 29",
        "cpc_title": "Ativo Biologico e Produto Agricola",
        "topic": "biological_assets_agriculture",
        "accounting_priority": "essential",
    },
    "CPC_16_R1_Estoques.pdf": {
        "cpc_number": "CPC 16 R1",
        "cpc_title": "Estoques",
        "topic": "inventories_costs",
        "accounting_priority": "essential",
    },
    "CPC_46_Mensuracao_Valor_Justo.pdf": {
        "cpc_number": "CPC 46",
        "cpc_title": "Mensuracao do Valor Justo",
        "topic": "fair_value_measurement",
        "accounting_priority": "essential",
    },
    "CPC_47_Receita_Contrato_Cliente.pdf": {
        "cpc_number": "CPC 47",
        "cpc_title": "Receita de Contrato com Cliente",
        "topic": "revenue_recognition",
        "accounting_priority": "essential",
    },
    "CPC_27_Ativo_Imobilizado.pdf": {
        "cpc_number": "CPC 27",
        "cpc_title": "Ativo Imobilizado",
        "topic": "fixed_assets_depreciation",
        "accounting_priority": "essential",
    },
    "CPC_01_R1_Reducao_Valor_Recuperavel_Ativos.pdf": {
        "cpc_number": "CPC 01 R1",
        "cpc_title": "Reducao ao Valor Recuperavel de Ativos",
        "topic": "impairment",
        "accounting_priority": "essential",
    },
    "CPC_06_R2_Arrendamentos.pdf": {
        "cpc_number": "CPC 06 R2",
        "cpc_title": "Arrendamentos",
        "topic": "leases",
        "accounting_priority": "essential",
    },
    "CPC_32_Tributos_sobre_Lucro.pdf": {
        "cpc_number": "CPC 32",
        "cpc_title": "Tributos sobre o Lucro",
        "topic": "income_taxes",
        "accounting_priority": "essential",
    },
    "CPC_48_Instrumentos_Financeiros.pdf": {
        "cpc_number": "CPC 48",
        "cpc_title": "Instrumentos Financeiros",
        "topic": "financial_instruments",
        "accounting_priority": "essential",
    },
    "CPC_40_R1_Instrumentos_Financeiros_Evidenciacao.pdf": {
        "cpc_number": "CPC 40 R1",
        "cpc_title": "Instrumentos Financeiros: Evidenciacao",
        "topic": "financial_instruments_disclosure",
        "accounting_priority": "essential",
    },
    "CPC_03_R2_Demonstracao_Fluxos_Caixa.pdf": {
        "cpc_number": "CPC 03 R2",
        "cpc_title": "Demonstracao dos Fluxos de Caixa",
        "topic": "cash_flow_statement",
        "accounting_priority": "complementary",
    },
    "CPC_09_R1_Demonstracao_Valor_Adicionado.pdf": {
        "cpc_number": "CPC 09 R1",
        "cpc_title": "Demonstracao do Valor Adicionado",
        "topic": "value_added_statement",
        "accounting_priority": "complementary",
    },
    "CPC_12_R1_Ajuste_a_Valor_Presente.pdf": {
        "cpc_number": "CPC 12 R1",
        "cpc_title": "Ajuste a Valor Presente",
        "topic": "present_value_adjustment",
        "accounting_priority": "complementary",
    },
    "CPC_20_R1_Custos_de_Emprestimos.pdf": {
        "cpc_number": "CPC 20 R1",
        "cpc_title": "Custos de Emprestimos",
        "topic": "borrowing_costs",
        "accounting_priority": "complementary",
    },
    "CPC_23_Politicas_Contabeis_Estimativas_Erros.pdf": {
        "cpc_number": "CPC 23",
        "cpc_title": "Politicas Contabeis, Mudanca de Estimativa e Retificacao de Erro",
        "topic": "accounting_policies_estimates_errors",
        "accounting_priority": "complementary",
    },
    "CPC_24_Evento_Subsequente.pdf": {
        "cpc_number": "CPC 24",
        "cpc_title": "Evento Subsequente",
        "topic": "subsequent_events",
        "accounting_priority": "complementary",
    },
    "CPC_25_Provisoes_Passivos_Contingentes_Ativos_Contingentes.pdf": {
        "cpc_number": "CPC 25",
        "cpc_title": "Provisoes, Passivos Contingentes e Ativos Contingentes",
        "topic": "provisions_contingencies",
        "accounting_priority": "complementary",
    },
    "CPC_28_Propriedade_para_Investimento.pdf": {
        "cpc_number": "CPC 28",
        "cpc_title": "Propriedade para Investimento",
        "topic": "investment_property",
        "accounting_priority": "complementary",
    },
}


SECTION_KEYWORDS = (
    "objetivo",
    "alcance",
    "definicoes",
    "definicao",
    "reconhecimento",
    "mensuracao",
    "divulgacao",
    "apresentacao",
    "disposicoes",
)


def cpc_document_metadata(path: Path) -> dict[str, Any]:
    base = CPC_REGISTRY.get(path.name)
    if not base:
        raise ValueError(f"CPC nao mapeado no pacote selecionado: {path.name}")
    priority = base["accounting_priority"]
    allowed_usage = (
        "accounting_interpretation"
        if priority == "essential"
        else "advanced_accounting_interpretation"
    )
    title = f"{base['cpc_number']} - {base['cpc_title']}"
    return {
        "title": title,
        "file_name": path.name,
        "source": ACCOUNTING_SOURCE,
        "source_scope": ACCOUNTING_SOURCE_SCOPE,
        "document_type": "accounting_standard",
        "accounting_priority": priority,
        "allowed_usage": allowed_usage,
        "is_financial_fact_source": False,
        "cpc_number": base["cpc_number"],
        "cpc_title": base["cpc_title"],
        "topic": base["topic"],
        "version": ACCOUNTING_KNOWLEDGE_VERSION,
    }


def detect_cpc_section(text: str, fallback: str) -> str:
    normalized = _normalize(text[:500])
    for keyword in SECTION_KEYWORDS:
        if re.search(rf"\b{re.escape(keyword)}\b", normalized):
            return keyword
    return fallback


def detect_cpc_item(text: str) -> str | None:
    cleaned = " ".join((text or "").split())
    match = re.search(r"(?:^|\s)(\d{1,3}[A-Z]?)\.\s", cleaned)
    return match.group(1) if match else None


def selected_cpc_paths(root: Path) -> list[Path]:
    return [
        *sorted((root / "01_essenciais_para_analise_dre").glob("*.pdf")),
        *sorted((root / "02_complementares_para_analise_avancada").glob("*.pdf")),
    ]


def build_cpc_chunks(
    document: DocumentMetadata,
    pages: list[tuple[int, str]],
    metadata: dict[str, Any],
) -> list[Chunk]:
    fallback_section = (
        "CPC essencial para analise de DRE"
        if metadata["accounting_priority"] == "essential"
        else "CPC complementar para analise avancada"
    )
    chunks: list[Chunk] = []
    chunk_index = 0
    for page, text in pages:
        for chunk in chunk_text(text, chunk_size=900, overlap=120):
            section = detect_cpc_section(chunk, fallback_section)
            cpc_item = detect_cpc_item(chunk)
            chunks.append(
                Chunk(
                    id=f"{document.id}:{page}:{chunk_index}",
                    document_id=document.id,
                    title=document.title,
                    company=document.company,
                    year=document.year,
                    document_type=document.document_type,
                    page=page,
                    chunk_index=chunk_index,
                    text=chunk,
                    section=section,
                    subsection=section if section != fallback_section else None,
                    cpc_number=str(metadata["cpc_number"]),
                    cpc_item=cpc_item,
                    accounting_priority=str(metadata["accounting_priority"]),
                    topic=str(metadata["topic"]),
                    allowed_usage=str(metadata["allowed_usage"]),
                    source_scope=str(metadata["source_scope"]),
                    is_financial_fact_source=False,
                    metadata={
                        "cpc_title": metadata["cpc_title"],
                        "file_name": metadata["file_name"],
                        "version": metadata["version"],
                    },
                )
            )
            chunk_index += 1
    return chunks


def _normalize(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text or "")
    return "".join(char for char in normalized if not unicodedata.combining(char)).lower()

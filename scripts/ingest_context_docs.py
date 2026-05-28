from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "SITE"
sys.path.insert(0, str(SITE))

from agrotech.db.postgres import connect
from agrotech.db.repositories import replace_document_chunks, upsert_document
from agrotech.domain import Chunk, DocumentMetadata
from agrotech.ingestion.chunker import chunk_text
from agrotech.ingestion.chunker import build_chunks
from agrotech.ingestion.document_classifier import classify_document
from agrotech.ingestion.metadata_extractor import build_cpc_chunks, cpc_document_metadata, selected_cpc_paths
from agrotech.ingestion.pdf_loader import load_pdf_pages
from agrotech.ingestion.text_cleaner import clean_text
from agrotech.rag.embeddings import hashing_embedding


META_RE = re.compile(r"^(Tipo|Ano):\s*(.+)$", re.I | re.M)

BUSINESS_GUIDE_TITLES = {
    "manual_boas_praticas_gestao_financeira_agronegocio.pdf": "Manual de boas práticas de gestão financeira para o agronegócio",
    "gestao_custos_empresas_rurais.pdf": "Gestão de custos para empresas rurais",
    "roteiro_verificacao_custos_viabilidade_economica.pdf": "Roteiro para verificação de custos e viabilidade econômica",
    "planilha_eletronica_gerenciamento_rural.pdf": "Planilha eletrônica para gerenciamento rural",
    "gestao_propriedade_rural_talhoes.pdf": "Gestão da propriedade rural por talhões",
    "custos_producao_rentabilidade.pdf": "Custos de produção e rentabilidade",
}

CPC_TITLES = {
    "CPC_00_R2_Estrutura_Conceitual.pdf": "CPC 00 R2 - Estrutura Conceitual",
    "CPC_01_R1_Reducao_Valor_Recuperavel_Ativos.pdf": "CPC 01 R1 - Reducao ao Valor Recuperavel de Ativos",
    "CPC_03_R2_Demonstracao_Fluxos_Caixa.pdf": "CPC 03 R2 - Demonstracao dos Fluxos de Caixa",
    "CPC_06_R2_Arrendamentos.pdf": "CPC 06 R2 - Arrendamentos",
    "CPC_09_R1_Demonstracao_Valor_Adicionado.pdf": "CPC 09 R1 - Demonstracao do Valor Adicionado",
    "CPC_12_R1_Ajuste_a_Valor_Presente.pdf": "CPC 12 R1 - Ajuste a Valor Presente",
    "CPC_16_R1_Estoques.pdf": "CPC 16 R1 - Estoques",
    "CPC_20_R1_Custos_de_Emprestimos.pdf": "CPC 20 R1 - Custos de Emprestimos",
    "CPC_23_Politicas_Contabeis_Estimativas_Erros.pdf": "CPC 23 - Politicas Contabeis, Mudanca de Estimativa e Retificacao de Erro",
    "CPC_24_Evento_Subsequente.pdf": "CPC 24 - Evento Subsequente",
    "CPC_25_Provisoes_Passivos_Contingentes_Ativos_Contingentes.pdf": "CPC 25 - Provisoes, Passivos Contingentes e Ativos Contingentes",
    "CPC_26_R1_Apresentacao_Demonstracoes_Contabeis.pdf": "CPC 26 R1 - Apresentacao das Demonstracoes Contabeis",
    "CPC_27_Ativo_Imobilizado.pdf": "CPC 27 - Ativo Imobilizado",
    "CPC_28_Propriedade_para_Investimento.pdf": "CPC 28 - Propriedade para Investimento",
    "CPC_29_Ativo_Biologico_Produto_Agricola.pdf": "CPC 29 - Ativo Biologico e Produto Agricola",
    "CPC_32_Tributos_sobre_Lucro.pdf": "CPC 32 - Tributos sobre o Lucro",
    "CPC_40_R1_Instrumentos_Financeiros_Evidenciacao.pdf": "CPC 40 R1 - Instrumentos Financeiros: Evidenciacao",
    "CPC_46_Mensuracao_Valor_Justo.pdf": "CPC 46 - Mensuracao do Valor Justo",
    "CPC_47_Receita_Contrato_Cliente.pdf": "CPC 47 - Receita de Contrato com Cliente",
    "CPC_48_Instrumentos_Financeiros.pdf": "CPC 48 - Instrumentos Financeiros",
}


def load_markdown_document(path: Path) -> tuple[DocumentMetadata, list[Chunk]]:
    raw = path.read_text(encoding="utf-8")
    metadata = {match.group(1).lower(): match.group(2).strip() for match in META_RE.finditer(raw)}
    document_type = classify_document(path.name, metadata.get("tipo")).document_type
    year = int(metadata.get("ano", "0"))
    title = clean_text(raw.splitlines()[0].lstrip("# ")) if raw.splitlines() else path.stem
    document = DocumentMetadata(
        id=path.stem,
        title=title,
        company="Contexto AgroTech",
        year=year,
        document_type=document_type,
        path=path,
        source=path.name,
    )

    chunks: list[Chunk] = []
    sections = re.split(r"\n(?=## )", raw)
    chunk_index = 0
    for section in sections:
        section_title = "Documento"
        first_line = section.strip().splitlines()[0] if section.strip() else ""
        if first_line.startswith("## "):
            section_title = first_line.lstrip("# ").strip()
        for text in chunk_text(clean_text(section), chunk_size=900, overlap=120):
            chunks.append(
                Chunk(
                    id=f"{path.stem}:{chunk_index}",
                    document_id=document.id,
                    title=document.title,
                    company=document.company,
                    year=document.year,
                    document_type=document.document_type,
                    page=1,
                    chunk_index=chunk_index,
                    text=text,
                    section=section_title,
                )
            )
            chunk_index += 1
    return document, chunks


def load_business_guide_pdf(path: Path) -> tuple[DocumentMetadata, list[Chunk]]:
    title = BUSINESS_GUIDE_TITLES.get(path.name, clean_text(path.stem.replace("_", " ")).title())
    document = DocumentMetadata(
        id=f"business-guide-{path.stem}",
        title=title,
        company="Guias de Gestão do Agronegócio",
        year=2024,
        document_type="business_guide",
        path=path,
        source=path.name,
    )
    pages = load_pdf_pages(path)
    if not pages:
        pages = [(1, f"Documento disponível para consulta: {title}.")]
    chunks = build_chunks(document, pages)
    return document, chunks


def load_cpc_pdf(path: Path) -> tuple[DocumentMetadata, list[Chunk]]:
    metadata = cpc_document_metadata(path)
    document = DocumentMetadata(
        id=f"cpc-{str(metadata['cpc_number']).lower().replace(' ', '-')}",
        title=str(metadata["title"]),
        company=str(metadata["source"]),
        year=2024,
        document_type=str(metadata["document_type"]),
        path=path,
        source=str(metadata["file_name"]),
        source_scope=str(metadata["source_scope"]),
        allowed_usage=str(metadata["allowed_usage"]),
        is_financial_fact_source=False,
        accounting_priority=str(metadata["accounting_priority"]),
        cpc_number=str(metadata["cpc_number"]),
        cpc_title=str(metadata["cpc_title"]),
        topic=str(metadata["topic"]),
        version=str(metadata["version"]),
        metadata={"file_name": path.name, "source": metadata["source"]},
    )
    pages = load_pdf_pages(path)
    if not pages:
        pages = [(1, f"Documento contabil disponivel para consulta metodologica: {metadata['title']}.")]
    return document, build_cpc_chunks(document, pages, metadata)


def main() -> None:
    context_dir = ROOT / "data" / "context"
    guide_dir = ROOT / "data" / "business_guides" / "raw"
    cpc_dir = ROOT / "data" / "accounting_knowledge" / "raw" / "cpc_contexto_contabil_selecionado"
    markdown_paths = sorted(context_dir.glob("*.md"))
    pdf_paths = sorted(guide_dir.glob("*.pdf"))
    cpc_paths = []
    if cpc_dir.exists():
        cpc_paths = selected_cpc_paths(cpc_dir)
    if not markdown_paths and not pdf_paths and not cpc_paths:
        raise SystemExit(
            "Nenhum documento contextual encontrado em data/context, data/business_guides/raw ou cpc_contexto_contabil_selecionado."
        )

    with connect() as conn:
        for path in markdown_paths:
            document, chunks = load_markdown_document(path)
            embeddings = [hashing_embedding(chunk.text) for chunk in chunks]
            document_id = upsert_document(conn, document)
            replace_document_chunks(conn, document_id, chunks, embeddings)
            print(f"Ingerido contexto: {document.title} ({document.document_type}, {len(chunks)} chunks).")
        for path in pdf_paths:
            document, chunks = load_business_guide_pdf(path)
            embeddings = [hashing_embedding(chunk.text) for chunk in chunks]
            document_id = upsert_document(conn, document)
            replace_document_chunks(conn, document_id, chunks, embeddings)
            print(f"Ingerido guia: {document.title} ({len(chunks)} chunks).")
        for path in cpc_paths:
            document, chunks = load_cpc_pdf(path)
            embeddings = [hashing_embedding(chunk.text) for chunk in chunks]
            document_id = upsert_document(conn, document)
            replace_document_chunks(conn, document_id, chunks, embeddings)
            print(f"Ingerido CPC: {document.title} ({len(chunks)} chunks).")
        conn.commit()


if __name__ == "__main__":
    main()

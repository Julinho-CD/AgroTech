import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from db_helpers import db_connection_or_skip
from scripts.ingest_accounting_knowledge import RAW_ROOT, load_cpc_document
from agrotech.ingestion.metadata_extractor import CPC_REGISTRY, cpc_document_metadata, selected_cpc_paths


def test_selected_cpc_registry_covers_all_package_pdfs():
    paths = selected_cpc_paths(RAW_ROOT)

    assert len(paths) == 20
    assert {path.name for path in paths} == set(CPC_REGISTRY)


def test_cpc_document_metadata_classifies_essential_and_complementary():
    essential = cpc_document_metadata(RAW_ROOT / "01_essenciais_para_analise_dre" / "CPC_29_Ativo_Biologico_Produto_Agricola.pdf")
    complementary = cpc_document_metadata(RAW_ROOT / "02_complementares_para_analise_avancada" / "CPC_20_R1_Custos_de_Emprestimos.pdf")

    assert essential["document_type"] == "accounting_standard"
    assert essential["accounting_priority"] == "essential"
    assert essential["allowed_usage"] == "accounting_interpretation"
    assert essential["is_financial_fact_source"] is False
    assert essential["topic"] == "biological_assets_agriculture"
    assert complementary["accounting_priority"] == "complementary"
    assert complementary["allowed_usage"] == "advanced_accounting_interpretation"


def test_cpc_loader_preserves_chunk_metadata():
    document, chunks, _ = load_cpc_document(
        RAW_ROOT / "01_essenciais_para_analise_dre" / "CPC_16_R1_Estoques.pdf"
    )

    assert document.document_type == "accounting_standard"
    assert document.cpc_number == "CPC 16 R1"
    assert document.topic == "inventories_costs"
    assert document.is_financial_fact_source is False
    assert chunks
    assert all(chunk.page >= 1 for chunk in chunks)
    assert all(chunk.cpc_number == "CPC 16 R1" for chunk in chunks)
    assert all(chunk.topic == "inventories_costs" for chunk in chunks)
    assert all(chunk.allowed_usage == "accounting_interpretation" for chunk in chunks)
    assert all(chunk.is_financial_fact_source is False for chunk in chunks)


def test_postgres_cpcs_have_structured_metadata_when_available():
    manager, conn = db_connection_or_skip()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_name = 'documents'
                  AND column_name IN ('accounting_priority', 'allowed_usage', 'source_scope')
                """
            )
            if len(cur.fetchall()) < 3:
                pytest.skip("Schema de metadados contabeis ainda nao aplicado.")
            cur.execute(
                """
                SELECT count(*)
                FROM documents
                WHERE document_type = 'accounting_standard'
                  AND accounting_priority IN ('essential', 'complementary')
                  AND allowed_usage IS NOT NULL
                  AND source_scope = 'external'
                  AND is_financial_fact_source = false
                  AND cpc_number IS NOT NULL
                  AND topic IS NOT NULL
                """
            )
            assert cur.fetchone()[0] == 20
            cur.execute(
                """
                SELECT count(*)
                FROM document_chunks dc
                JOIN documents d ON d.id = dc.document_id
                WHERE d.document_type = 'accounting_standard'
                  AND dc.metadata ? 'cpc_number'
                  AND dc.metadata ? 'topic'
                  AND dc.metadata ? 'allowed_usage'
                  AND dc.metadata ? 'is_financial_fact_source'
                """
            )
            assert cur.fetchone()[0] > 0
    finally:
        manager.__exit__(None, None, None)

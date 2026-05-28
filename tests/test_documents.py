import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from agrotech.documents import list_companies, list_documents


def test_document_catalog_recognizes_mojibake_slc_filename(tmp_path):
    pdf_path = tmp_path / "SLC AgrÃ­cola S.A 2021.pdf"
    pdf_path.write_bytes(b"")

    documents = list_documents(tmp_path)

    assert len(documents) == 1
    assert documents[0].company == "SLC Agrícola"
    assert documents[0].year == 2021
    assert documents[0].id == "slc-agricola-2021"
    assert documents[0].title == "DRE SLC Agrícola 2021"


def test_document_catalog_has_expected_dres():
    documents = list_documents()

    assert len(documents) == 25
    assert {document.company for document in documents} == {
        "Boa Safra",
        "BrasilAgro",
        "Pomifrutas",
        "SLC Agrícola",
    }
    assert all(document.company != "Empresa nao identificada" for document in documents)
    assert all(document.document_type == "financial_primary" for document in documents)


def test_company_catalog_groups_years():
    companies = list_companies()

    assert {"name": "Boa Safra", "years": [2019, 2020, 2021, 2022, 2023, 2024, 2025]} in companies
    assert {"name": "BrasilAgro", "years": [2020, 2021, 2022, 2023, 2024, 2025]} in companies
    assert {"name": "Pomifrutas", "years": [2019, 2020, 2021, 2022, 2023]} in companies
    assert {"name": "SLC Agrícola", "years": [2019, 2020, 2021, 2022, 2023, 2024, 2025]} in companies

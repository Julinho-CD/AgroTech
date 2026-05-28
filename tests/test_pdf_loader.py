import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from agrotech.documents import list_documents
from agrotech.ingestion.pdf_loader import load_pdf_pages


def test_pdf_loader_extracts_pages_with_page_numbers():
    document = next(doc for doc in list_documents() if doc.company == "BrasilAgro" and doc.year == 2022)

    pages = load_pdf_pages(document.path)

    assert pages
    assert pages[0][0] == 1
    assert isinstance(pages[0][1], str)
    assert len(pages[0][1]) > 100


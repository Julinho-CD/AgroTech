from __future__ import annotations

from pathlib import Path

from .text_cleaner import clean_text


def load_pdf_pages(path: Path) -> list[tuple[int, str]]:
    """Extrai texto pagina a pagina.

    PyMuPDF costuma estar disponivel no projeto original. O fallback com pypdf
    mantem o pipeline utilizavel em ambientes mais simples.
    """
    try:
        import fitz  # type: ignore

        document = fitz.open(path)
        pages = [
            (page_number + 1, clean_text(document.load_page(page_number).get_text("text")))
            for page_number in range(document.page_count)
        ]
        document.close()
        return [(page, text) for page, text in pages if text]
    except Exception:
        pass

    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(path))
        pages = []
        for page_number, page in enumerate(reader.pages, start=1):
            pages.append((page_number, clean_text(page.extract_text() or "")))
        return [(page, text) for page, text in pages if text]
    except Exception:
        return []


import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from agrotech.ingestion.chunker import chunk_text
from agrotech.rag.embeddings import hashing_embedding


def test_chunk_text_splits_with_overlap():
    text = " ".join(f"token{i}" for i in range(300))

    chunks = chunk_text(text, chunk_size=120, overlap=20)

    assert len(chunks) > 1
    assert all(len(chunk) <= 140 for chunk in chunks)


def test_hashing_embedding_has_stable_dimension():
    vector = hashing_embedding("receita liquida brasilagro")

    assert len(vector) == 384
    assert any(value != 0 for value in vector)


import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

from agrotech.domain import Chunk
from agrotech.rag.reranker import rerank_chunks


def _chunk(identifier, text, score):
    return Chunk(
        id=identifier,
        document_id="d1",
        title="Documento",
        company="BrasilAgro",
        year=2022,
        document_type="financial_primary",
        page=1,
        chunk_index=0,
        text=text,
        score=score,
    )


def test_reranker_promotes_exact_financial_terms():
    chunks = [
        _chunk("a", "Texto geral sobre notas explicativas.", 0.6),
        _chunk("b", "Demonstração do resultado com receita líquida e lucro líquido.", 0.5),
    ]

    reranked = rerank_chunks("receita líquida lucro líquido", chunks, top_k=2)

    assert reranked[0].id == "b"


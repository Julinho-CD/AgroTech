from __future__ import annotations

from dataclasses import replace
import re
import unicodedata

from agrotech.domain import Chunk


TERM_RE = re.compile(r"[a-z0-9]{3,}")


def rerank_chunks(question: str, chunks: list[Chunk], *, top_k: int) -> list[Chunk]:
    query = _normalize(question)
    query_terms = set(TERM_RE.findall(query))
    if not chunks or not query_terms:
        return chunks[:top_k]

    ranked: list[Chunk] = []
    for chunk in chunks:
        text = _normalize(chunk.text)
        terms = set(TERM_RE.findall(text))
        lexical = len(query_terms & terms) / max(len(query_terms), 1)
        phrase_bonus = _phrase_bonus(query, text)
        source_bonus = 0.05 if "demonstracao do resultado" in text or "gestao" in text else 0.0
        score = (0.65 * chunk.score) + (0.25 * lexical) + (0.10 * phrase_bonus) + source_bonus
        ranked.append(replace(chunk, score=score))
    ranked.sort(key=lambda item: item.score, reverse=True)
    return ranked[:top_k]


def _phrase_bonus(query: str, text: str) -> float:
    phrases = (
        "receita liquida",
        "lucro liquido",
        "resultado financeiro",
        "despesas operacionais",
        "prejuizo liquido",
        "custos de producao",
        "gestao financeira",
    )
    return min(1.0, sum(1 for phrase in phrases if phrase in query and phrase in text) * 0.35)


def _normalize(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text or "")
    return "".join(char for char in normalized if not unicodedata.combining(char)).lower()


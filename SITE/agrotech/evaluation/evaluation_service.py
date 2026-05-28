from __future__ import annotations

import re
from typing import Any


TOKEN_RE = re.compile(r"[a-zA-ZÀ-ÿ0-9]{3,}")


def _tokens(text: str) -> set[str]:
    return {token.lower() for token in TOKEN_RE.findall(text or "")}


def calculate_basic_metrics(
    *,
    question: str,
    answer: str,
    sources: list[dict[str, Any]],
    expected_terms: list[str] | None = None,
    expected_source_types: list[str] | None = None,
) -> dict[str, float | None]:
    answer_tokens = _tokens(answer)
    question_tokens = _tokens(question)
    source_text = " ".join(str(source.get("chunk_excerpt", "")) for source in sources)
    source_tokens = _tokens(source_text)

    faithfulness = _overlap_ratio(answer_tokens, source_tokens)
    answer_relevancy = _overlap_ratio(question_tokens, answer_tokens)
    context_precision = _context_precision(question_tokens, sources)

    token_context_recall = None
    if expected_terms:
        expected = set()
        for term in expected_terms:
            expected |= _tokens(term)
        token_context_recall = len(expected & source_tokens) / max(len(expected), 1)
    elif expected_source_types:
        found_types = {str(source.get("document_type", "")) for source in sources}
        token_context_recall = len(set(expected_source_types) & found_types) / max(len(expected_source_types), 1)

    return {
        "faithfulness": round(faithfulness, 4),
        "answer_relevancy": round(answer_relevancy, 4),
        "context_precision": round(context_precision, 4),
        "context_recall": round(token_context_recall, 4) if token_context_recall is not None else None,
        "token_context_recall": round(token_context_recall, 4) if token_context_recall is not None else None,
    }


def _overlap_ratio(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left)


def _context_precision(question_tokens: set[str], sources: list[dict[str, Any]]) -> float:
    if not sources or not question_tokens:
        return 0.0
    useful = 0
    for source in sources:
        source_tokens = _tokens(str(source.get("chunk_excerpt", "")))
        if question_tokens & source_tokens:
            useful += 1
    return useful / len(sources)

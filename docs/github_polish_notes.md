# GitHub Portfolio Polish Notes

## Repository metadata

`gh` was not available in the local environment, so repository description and topics need to be configured manually in GitHub.

Recommended description:

> GenAI/RAG application for agribusiness financial statement analysis with structured data, PostgreSQL/pgvector, source traceability and response evaluation.

Recommended topics:

```text
python, generative-ai, rag, llm, embeddings, pgvector, postgresql, flask, financial-analysis, data-science
```

## Manual validation checklist

- Confirm whether public screenshots/GIFs can be added under `docs/assets/`.
- Confirm the PwC/Fatec challenge material in `docs/challenge/` can remain public.
- Keep evaluation metrics aligned with `docs/results/agrotech_v1_results.json` and `docs/evaluation_report_v1.md`.

## Test run notes

Local validation on the public clone:

- `python -m compileall .`: passed.
- `pytest -q`: `54 passed`, `7 skipped`, `6 failed`.

The failing tests depend on raw/local source documents that are not present in the public clone:

- selected CPC PDFs expected by `tests/test_accounting_knowledge_ingestion.py`;
- DRE catalog files expected by `tests/test_documents.py`;
- real PDF ingestion examples expected by `tests/test_ingestion.py` and `tests/test_pdf_loader.py`;
- retriever content expected by `tests/test_retriever.py`.

This does not indicate a documentation regression from the portfolio polish, but the repository should either document the required local files more explicitly or mark those tests as integration tests that require the private/local document package.

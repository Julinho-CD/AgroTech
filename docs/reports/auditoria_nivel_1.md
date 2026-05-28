# Auditoria Nivel 1 — MVP funcional

Status: APROVADO apos correcoes.

## Escopo validado

- 25 PDFs de DRE catalogados em `DREs/`.
- Empresas reconhecidas: Boa Safra, BrasilAgro, Pomifrutas e SLC Agricola.
- PostgreSQL local executando via Docker.
- Extensao `pgvector` habilitada.
- Tabelas minimas existentes: `companies`, `documents`, `document_chunks`, `chunk_embeddings`, `questions`, `answers`, `answer_sources`.
- Chunks e embeddings persistidos no banco.
- Retriever usando pgvector com filtros por empresa, ano e tipo documental.
- Endpoint `/ask` retornando resposta, fontes e `answer_id`.
- Interacao persistida em `questions`, `answers` e `answer_sources`.

## Contagens atuais

| Empresa | Documentos | Chunks | Embeddings |
|---|---:|---:|---:|
| Boa Safra | 7 | 2654 | 2654 |
| BrasilAgro | 6 | 2048 | 2048 |
| Pomifrutas | 5 | 703 | 703 |
| SLC Agricola | 7 | 3554 | 3554 |

Total de DREs: 25.

Total de embeddings de DRE: 8959.

## Validacoes executadas

```text
python scripts\init_db.py
python scripts\ingest_dres.py
python scripts\validate_postgres.py
python scripts\test_vector_search.py "receita liquida BrasilAgro 2022" --company BrasilAgro --year 2022
python scripts\test_vector_search.py "resultado Pomifrutas 2021" --company Pomifrutas --year 2021
pytest -q
```

Resultado dos testes:

```text
25 passed
```

## Observacoes

- O LLM externo continua opcional; por padrao, a resposta e extrativa e fundamentada nos chunks recuperados.
- Recursos de Nivel 2 existentes no projeto, como documentos contextuais e metricas heuristicas, nao sao pre-requisitos do Nivel 1.
- Arquivos legados de prototipo antigo ainda podem ser removidos ou arquivados em uma fase de limpeza, mas nao bloqueiam o fluxo MVP funcional.

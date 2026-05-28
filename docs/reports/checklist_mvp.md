# Checklist do MVP AgroTech

- [x] DREs locais catalogadas por empresa e ano.
- [x] PDFs processados em chunks com metadados.
- [x] Endpoint de pergunta retorna resposta e fontes.
- [x] Interface web mostra chat e fontes recuperadas.
- [x] Schema inicial PostgreSQL + pgvector criado.
- [x] README explica execucao, arquitetura e limitacoes.
- [x] Testes basicos adicionados.
- [x] Scripts persistem chunks e embeddings no PostgreSQL quando o banco esta disponivel.
- [x] `/ask` tenta busca vetorial no pgvector em modo `auto` e suporta modo `pgvector`.
- [x] Camada de prompt fundamentado e LLM local via Ollama adicionada.
- [x] Perguntas fora do escopo retornam limitacao.
- [x] PostgreSQL local + pgvector validado em runtime via Docker.
- [x] Todos os 25 PDFs de DRE foram reconhecidos no catalogo local.
- [x] Boa Safra, BrasilAgro, Pomifrutas e SLC Agricola sao identificadas corretamente.
- [x] Todos os 25 PDFs foram ingeridos no PostgreSQL, totalizando 8959 embeddings de DRE.
- [x] `/ask` validado em modo `AGROTECH_RAG_BACKEND=pgvector`, com fontes e persistencia em `questions`, `answers` e `answer_sources`.
- [x] Testes de catalogo, PDF, chunking, banco, ingestao, retriever e endpoint passam localmente.

## Validacao atual

```text
pytest -q
25 passed
```

```text
Documentos financial_primary no banco: 25
Embeddings de DRE no banco: 8959
Empresas: Boa Safra, BrasilAgro, Pomifrutas, SLC Agricola
```

## Fora do Nivel 1

- Dataset de avaliacao amplo.
- Busca hibrida.
- Reranking.
- Metricas avancadas.
- Analise contabil estruturada.

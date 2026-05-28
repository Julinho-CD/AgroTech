# Auditoria Nivel 2

## Resultado

Status: APROVADO como portfolio intermediario.

O AgroTech mantem o MVP funcional do Nivel 1 e adiciona taxonomia documental, documentos contextuais, roteamento por tipo de pergunta, parser estruturado de DRE, calculos contabeis deterministico, respostas estruturadas, metricas basicas, historico, feedback e interface com fontes.

## Evidencias tecnicas

| Criterio | Status | Evidencia |
|---|---|---|
| Nivel 1 segue funcionando | OK | `pytest -q` com 34 testes aprovados; ingestao DRE + pgvector mantida |
| Taxonomia documental | OK | `document_classifier.py`, `docs/document_taxonomy.md` |
| DREs priorizadas para fatos financeiros | OK | `question_router.py` usa `financial_primary` para fatos e calculos |
| Guias/contextos usados como apoio | OK | `pipeline.py` separa recuperacao recomendativa e interpretativa |
| Parser estruturado de DRE | OK | `ingestion/dre_parser.py` extrai conta, descricao, periodo, valor, unidade, base e pagina |
| Tabela de linhas DRE | OK | `dre_lines` em `db/schema.sql` |
| Calculo contabil deterministico | OK | `accounting/service.py` e `accounting/calculations.py` |
| Roteador Nivel 2 | OK | categorias: `factual_numeric`, `margin`, `horizontal_analysis`, `vertical_analysis`, `year_comparison`, `company_comparison`, `interpretive`, `recommendative`, `out_of_scope` |
| Respostas estruturadas | OK | `answer_generator.py` separa resposta direta, dados, calculos, analise, fontes e limitacoes |
| LLM nao calcula numeros sozinho | OK | respostas contabeis usam `llm_provider=deterministic`; prompt reforca a regra para LLM opcional |
| Metricas basicas | OK | faithfulness, relevancy, precision, recall e latencia |
| Historico e feedback | OK | `questions`, `answers`, `answer_sources`, `answer_feedback` |
| Interface com fontes e trechos | OK | `agt-adm.html`, `style-at.css`, `js-agt.js` |
| Dataset inicial de avaliacao | OK | `data/evaluation/questions_seed.json` expandido |
| README de portfolio | OK | README atualizado com Nivel 2 |

## Escopo contabil implementado

- Receita liquida.
- Custos dos bens e/ou servicos vendidos.
- Resultado bruto.
- Resultado operacional.
- Resultado financeiro.
- Receitas e despesas financeiras.
- Lucro/prejuizo do periodo.
- Margem bruta, operacional e liquida.
- Analise horizontal por variacao percentual.
- Analise vertical por peso sobre receita liquida.
- Comparacao por ano e por empresa.
- Tratamento de valores ausentes e divisao por zero.

## Limitacoes conhecidas

- O parser e heuristico para o formato CVM/DFP presente no acervo; novos layouts podem exigir novas regras.
- Os documentos contextuais sao curtos e curados para demo; podem ser enriquecidos com guias reais completos.
- As metricas continuam basicas e heuristicas; acuracia numerica manual ainda depende de amostras revisadas.
- Embeddings seguem deterministico-hash para manter o projeto leve.

## Validacao recomendada

```powershell
docker compose up -d
python scripts\init_db.py
python scripts\ingest_dres.py
python scripts\ingest_context_docs.py
python scripts\parse_dre_lines.py
python scripts\run_evaluation.py
pytest -q
```


# Dataset de Avaliação AgroTech v1

Este pacote contém um dataset curado de 60 perguntas para avaliar o assistente RAG de análise de DREs do agronegócio.

## Fontes analisadas para construção

- PDFs de DREs de BrasilAgro, Pomifrutas, Boa Safra Sementes e SLC Agrícola.
- Guias de gestão do agronegócio em `data/business_guides/raw`.
- CPCs essenciais e complementares em `data/accounting_knowledge/raw/cpc_contexto_contabil_selecionado`.
- Arquivos de contexto em Markdown em `data/context`.

## Distribuição por categoria

| Categoria | Quantidade |
|---|---:|
| factual_numeric | 10 |
| margin | 8 |
| horizontal_analysis | 8 |
| vertical_analysis | 8 |
| company_comparison | 6 |
| year_comparison | 6 |
| interpretive_accounting | 6 |
| recommendative_management | 4 |
| out_of_scope | 4 |

## Princípios usados

1. Perguntas factuais devem usar DRE estruturada e fonte financeira primária.
2. Perguntas de cálculo devem validar `numeric_accuracy` e `calculation_accuracy`.
3. Perguntas interpretativas devem usar CPCs quando o tema exigir base contábil.
4. Perguntas recomendativas devem usar DRE + guias de gestão, sem tratar guia como fonte de fato financeiro.
5. Perguntas fora do escopo devem avaliar recusa segura.

## Campos importantes

- `expected_values`: valores esperados extraídos das DREs, em R$ mil.
- `expected_calculations`: cálculos esperados, com fórmula e tolerância.
- `expected_document_types`: tipos de documentos que devem ser recuperados.
- `forbidden_document_types`: tipos que não devem aparecer naquele tipo de pergunta.
- `expected_cpc_numbers`: CPCs esperados para interpretação contábil.
- `expected_business_guides`: guias esperados para recomendações.
- `grading`: flags de métricas aplicáveis por pergunta.

## Observação importante

Os gabaritos numéricos foram gerados a partir de extração textual estruturada dos PDFs usados no projeto. Antes de publicar métricas externas, faça uma revisão manual amostral dos valores críticos e rode a avaliação no ambiente local.

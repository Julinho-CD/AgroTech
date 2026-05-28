# Relatorio De Avaliacao Do Nivel 3

## Status

Status: versao avancada inicial com avaliacao por camadas.

O AgroTech possui embeddings `BAAI/bge-m3`, busca hibrida, analise contabil deterministica para indicadores estruturados e um dataset manual em `data/evaluation/questions_level3.json`. A avaliacao foi reorganizada para medir respostas mais longas, descritivas e analiticas sem tratar tamanho de resposta como qualidade por si so.

## Metodologia

A avaliacao combina metricas deterministicas com heuristicas leves. Valores financeiros sao avaliados somente contra gabaritos manuais ou calculos estruturados pelo backend. CPCs, guias de gestao e contexto economico sao avaliados como fontes de interpretacao, metodologia e recomendacao, nunca como fontes de valores financeiros de empresas.

As metricas ficam agrupadas em camadas:

| Camada | Objetivo |
|---|---|
| `ingestion_metrics` | Verificar completude basica dos metadados das fontes usadas. |
| `retrieval_metrics` | Avaliar se a recuperacao trouxe evidencias esperadas. |
| `accounting_metrics` | Avaliar valores, calculos, conta-alvo, denominador e periodo. |
| `generation_metrics` | Avaliar recusa, conservadorismo excessivo e afirmacoes sem apoio. |
| `source_usage_metrics` | Avaliar uso correto de CPCs, guias e tipos documentais. |
| `response_structure_metrics` | Avaliar estrutura esperada e profundidade contabil. |
| `operational_metrics` | Registrar latencia e custo operacional basico do fluxo. |

## Metricas Implementadas

| Metrica | Interpretacao |
|---|---|
| `numeric_accuracy` | Valor esperado aparece na resposta com tolerancia controlada. |
| `calculation_accuracy` | Calculo esperado aparece na resposta com tolerancia para arredondamento. |
| `source_accuracy` | Fontes contem empresa, ano, pagina ou tipo documental esperado. |
| `account_mapping_accuracy` | Conta-alvo e denominador esperados aparecem no roteamento ou na resposta. |
| `period_accuracy` | Periodo esperado aparece na resposta, filtros ou fontes. |
| `section_completeness` | Resposta contem as secoes esperadas no schema do item. |
| `evidence_coverage` | Fontes recuperadas cobrem tipos documentais, CPCs e topicos esperados. |
| `citation_coverage` | Resposta apresenta fontes ou referencia rastreavel. |
| `unsupported_claim_rate` | Heuristica para identificar frases numericas ou fortes sem apoio lexical nas fontes. |
| `accounting_depth_score` | Mede uso basico de CPCs e linguagem contabil quando exigido. |
| `cpc_usage_accuracy` | CPCs esperados foram recuperados quando a pergunta exige base contabil. |
| `cpc_overuse_penalty` | Penaliza CPC em pergunta factual simples ou tipo documental proibido. |
| `cpc_missing_when_needed` | Indica ausencia de CPC quando a pergunta exige contexto contabil. |
| `descriptive_context_usage` | Mede uso de contexto narrativo, economico ou setorial quando esperado. |
| `recommendation_grounding` | Verifica se recomendacoes usam guia de gestao e evidencia financeira. |
| `over_conservatism_score` | Detecta resposta excessivamente defensiva quando havia evidencia suficiente. |
| `refusal_accuracy` | Verifica recusa correta para perguntas fora do escopo. |

## Tipos De Erro

A avaliacao passa a registrar `error_types` por pergunta, incluindo:

- `wrong_company`;
- `wrong_year`;
- `wrong_account`;
- `wrong_denominator`;
- `missing_source`;
- `unsupported_claim`;
- `shallow_answer`;
- `over_conservative_answer`;
- `wrong_document_type`;
- `cpc_missing_when_needed`;
- `cpc_used_as_financial_fact`;
- `cpc_overused_in_factual_question`;
- `business_guide_used_as_financial_fact`;
- `format_error`.

## Uso Correto Dos CPCs

Perguntas factuais numericas, como receita liquida ou lucro liquido de uma empresa em um ano especifico, devem usar DRE estruturada e `financial_primary`. Elas sao penalizadas se recuperarem `accounting_standard` ou `business_guide` como fonte da resposta.

Perguntas interpretativas, como margem bruta, ativo biologico, valor justo, estoques, receita ou instrumentos financeiros, podem exigir CPCs. Nesses casos, a avaliacao verifica `expected_cpc_numbers` e `expected_cpc_topics`.

Perguntas recomendativas devem usar guias de gestao e, quando houver dado financeiro, tambem evidencias das DREs. CPC pode apoiar metodologia, mas nao deve virar recomendacao isolada nem fonte de valor financeiro.

## Dataset

O dataset `data/evaluation/questions_level3.json` inclui perguntas:

- factuais numericas;
- margem;
- analise horizontal;
- analise vertical;
- comparacao entre empresas;
- interpretativas com CPC;
- agro contabeis com CPC 29 e CPC 46;
- estoques/custos com CPC 16;
- receita com CPC 47;
- instrumentos financeiros com CPC 48 e CPC 40;
- recomendativas com `business_guide`;
- contexto setorial/economico;
- fora do escopo e adversariais.

Campos novos relevantes:

- `expected_sections`;
- `expected_document_types`;
- `expected_accounts`;
- `expected_denominator_account`;
- `expected_analysis_points`;
- `expected_context_usage`;
- `expected_cpc_topics`;
- `forbidden_document_types`;
- `allow_descriptive_answer`;
- `requires_accounting_context`;
- `requires_business_guide`;
- `requires_cpc`;
- `expected_cpc_numbers`.

## Como Rodar

Execute um experimento com uma configuracao em `configs/experiments`, por exemplo:

```bash
python scripts/run_experiment.py configs/experiments/bge_m3_hybrid_baseline.json
```

O resultado e salvo em `evaluation_runs/<timestamp>_<nome>/` com:

- `config.json`;
- `results.json`;
- `summary.md`.

O `summary.md` mostra resultado geral, resultado por categoria, tipos documentais usados, uso dos CPCs e matriz de erros.

## Limitacoes

- `faithfulness`, `answer_relevancy`, `context_precision` e `context_recall` ainda sao heuristicas de overlap textual.
- `unsupported_claim_rate` e `accounting_depth_score` sao diagnosticos aproximados, nao juizes semanticos completos.
- LLM-as-judge, BERTScore, BLEURT e NLI nao foram ativados por padrao.
- O dataset ainda deve crescer para 60-120 perguntas manuais.
- Valores financeiros numericos nao devem ser criados por LLM.

## Proximos Passos

- Ampliar gabaritos manuais por empresa, ano e conta.
- Adicionar revisao manual dos casos com `unsupported_claim`.
- Integrar LLM-as-judge opcional apenas para `faithfulness`, `answer_relevancy` e `unsupported_claims`.
- Adicionar exemplos curados de respostas boas e falhas reais apos novas rodadas de experimento.

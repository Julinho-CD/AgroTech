# Relatório de Avaliação v1 - AgroTech

Dataset: `data/evaluation/questions_agrotech_v1.json`  
Resultado versionável: `docs/results/agrotech_v1_results.json`

## Visão geral

Esta rodada documenta a avaliação validada do AgroTech v1 em 60 perguntas curadas. O conjunto cobre consultas factuais, margens, análises horizontais e verticais, comparações entre empresas, comparações entre anos, interpretação contábil, recomendações gerenciais e perguntas fora do escopo.

O desafio original pedia cuidados para reduzir alucinações do modelo. Nesta versão, isso foi tratado por três estratégias principais: cálculo determinístico em Python, recuperação de fontes rastreáveis e avaliação em dataset curado.

As métricas não garantem ausência total de alucinação, mas reduzem significativamente o risco de respostas inventadas dentro do escopo avaliado, especialmente porque valores e cálculos vêm de dados estruturados e não de geração livre do modelo.

## Ambiente

Os números abaixo correspondem à rodada validada com recuperação estruturada/pgvector registrada em 2026-05-19. Em 2026-05-28, o comando de avaliação foi executado novamente neste ambiente, mas o Docker/PostgreSQL não estava disponível; por isso, a execução caiu no fallback local. Essa execução confirmou que o comando roda com os novos caminhos, mas não substitui a rodada validada e não foi mantida como resultado versionável.

## Distribuição por categoria

| Categoria | Perguntas |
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

## Métricas de precisão financeira

| Métrica | Valor |
|---|---:|
| Numeric accuracy | 1,0000 |
| Calculation accuracy | 1,0000 |
| Source accuracy | 1,0000 |
| Period accuracy | 1,0000 |
| Account mapping accuracy | 0,8542 |

## Métricas de recuperação e fontes

| Métrica | Valor |
|---|---:|
| Context precision | 0,8619 |
| Financial context recall | 0,8869 |
| Structured evidence recall | 0,6622 |
| CPC recall | 0,7222 |
| Business guide recall | 1,0000 |
| Citation coverage | 1,0000 |

## Métricas de resposta

| Métrica | Valor |
|---|---:|
| Section completeness | 0,9310 |
| Refusal accuracy | 1,0000 |
| Unsupported claim rate | 0,1551 |

## Matriz de erros

| Erro | Ocorrências |
|---|---:|
| over_conservative_answer | 9 |
| unsupported_claim | 9 |
| wrong_account | 5 |

## Interpretação dos resultados

- Cálculos financeiros não são deixados para o LLM; o sistema calcula indicadores a partir das linhas estruturadas da DRE.
- As respostas citam fontes e páginas quando disponíveis.
- `source_accuracy` e `citation_coverage` indicam que o sistema tende a citar documentos corretos dentro do recorte avaliado.
- `account_mapping_accuracy` mostra que ainda há espaço para melhorar normalização e roteamento de contas.
- `unsupported_claim_rate` deve ser acompanhado com revisão manual, pois parte da métrica depende de heurísticas.
- CPCs e guias de gestão são avaliados como contexto metodológico e gerencial, não como fonte de valores financeiros das empresas.

## Pontos em melhoria

- Melhorar `account_mapping_accuracy`.
- Acompanhar `cpc_usage_accuracy` em perguntas interpretativas.
- Reduzir `unsupported_claim_rate`.
- Melhorar perguntas compostas.
- Melhorar roteamento de comparações multi-conta.

## Como reproduzir

```powershell
python scripts\run_evaluation.py --dataset data/evaluation/questions_agrotech_v1.json --report docs/evaluation_report_v1.md --results docs/results/agrotech_v1_results.json
```

Para reproduzir os resultados principais, o PostgreSQL com pgvector deve estar acessível e os documentos precisam ter sido ingeridos previamente.

## Limitações

- As métricas são determinísticas e heurísticas; elas ajudam a comparar rodadas, mas não substituem revisão contábil.
- Gabaritos numéricos dependem da DRE estruturada e devem passar por revisão manual amostral antes de divulgação externa.
- O projeto não fornece recomendação financeira, contábil, fiscal ou de investimento.

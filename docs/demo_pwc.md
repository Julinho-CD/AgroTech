# Demo PwC/Fatec - Comparação de DREs 2021

## Escopo

Esta demo reproduz o núcleo do desafio PwC/Fatec: escolher empresas do agronegócio, usar DREs de 2021 e aplicar IA generativa com evidências, cálculos, fontes rastreáveis e validação.

Empresas usadas:

- BrasilAgro
- Pomifrutas

Pergunta principal:

> Compare as DREs de 2021 da BrasilAgro e da Pomifrutas, destacando receita, custos, margem, resultado financeiro, lucro/prejuízo e principais diferenças.

## Prompt de controle

Responda apenas com base nas DREs estruturadas e nos trechos recuperados. Não estime valores ausentes. Separe fatos financeiros, cálculos, análise contábil, fontes e limitações. Quando as contas não forem perfeitamente equivalentes entre empresas, sinalize a limitação.

## Síntese executiva

Em 2021, a BrasilAgro operou em escala muito superior à Pomifrutas. A BrasilAgro apresentou receita líquida de R$ 662.952 mil, lucro/prejuízo consolidado de R$ 317.646 mil e margem líquida de 47,91%. A Pomifrutas apresentou receita de venda de R$ 15.696 mil, lucro/prejuízo consolidado de R$ 288 mil e margem líquida de 1,83%.

A principal diferença está na escala e na rentabilidade: a BrasilAgro teve resultado bruto e lucro líquido muito maiores, apesar de custos relevantes. A Pomifrutas teve resultado operacional negativo em 2021, compensado parcialmente por resultado financeiro positivo.

## Tabela comparativa

Valores em R$ mil, base consolidada.

| Indicador | BrasilAgro 2021 | Pomifrutas 2021 | Diferença |
|---|---:|---:|---:|
| Receita usada na análise | 662.952 | 15.696 | 647.256 |
| Custos dos bens e/ou serviços vendidos | -729.145 | -12.422 | -716.723 |
| Resultado bruto | 491.524 | 3.274 | 488.250 |
| Margem bruta | 74,14% | 20,86% | 53,28 p.p. |
| Resultado operacional | 394.119 | -566 | 394.685 |
| Resultado financeiro | -95.988 | 546 | -96.534 |
| Lucro/prejuízo consolidado do período | 317.646 | 288 | 317.358 |
| Margem líquida | 47,91% | 1,83% | 46,08 p.p. |

## Evidências financeiras

| Empresa | Conta | Valor | Fonte |
|---|---|---:|---|
| BrasilAgro | Receita Líquida | 662.952 | DRE BrasilAgro 2021, p. 21, Consolidado |
| BrasilAgro | Custo dos Bens e/ou Serviços Vendidos | -729.145 | DRE BrasilAgro 2021, p. 21, Consolidado |
| BrasilAgro | Resultado Bruto | 491.524 | DRE BrasilAgro 2021, p. 21, Consolidado |
| BrasilAgro | Resultado Financeiro | -95.988 | DRE BrasilAgro 2021, p. 21, Consolidado |
| BrasilAgro | Lucro/Prejuízo Consolidado do Período | 317.646 | DRE BrasilAgro 2021, p. 21, Consolidado |
| Pomifrutas | Receita de Venda de Bens e/ou Serviços | 15.696 | DRE Pomifrutas 2021, p. 18, Consolidado |
| Pomifrutas | Custo dos Bens e/ou Serviços Vendidos | -12.422 | DRE Pomifrutas 2021, p. 18, Consolidado |
| Pomifrutas | Resultado Bruto | 3.274 | DRE Pomifrutas 2021, p. 18, Consolidado |
| Pomifrutas | Resultado Financeiro | 546 | DRE Pomifrutas 2021, p. 18, Consolidado |
| Pomifrutas | Lucro/Prejuízo Consolidado do Período | 288 | DRE Pomifrutas 2021, p. 18, Consolidado |

## Cálculos

| Cálculo | Fórmula | Resultado |
|---|---|---:|
| Margem bruta BrasilAgro | 491.524 / 662.952 x 100 | 74,14% |
| Margem bruta Pomifrutas | 3.274 / 15.696 x 100 | 20,86% |
| Margem líquida BrasilAgro | 317.646 / 662.952 x 100 | 47,91% |
| Margem líquida Pomifrutas | 288 / 15.696 x 100 | 1,83% |
| Peso dos custos BrasilAgro | -729.145 / 662.952 x 100 | -109,99% |
| Peso dos custos Pomifrutas | -12.422 / 15.696 x 100 | -79,14% |

## Análise contábil

A comparação usa DREs consolidadas e valores em R$ mil. A BrasilAgro apresenta estrutura de DRE com abertura de receita líquida e movimentação de valor justo de ativos biológicos/produtos agrícolas; por isso, a leitura de receita exige cuidado. Para manter rastreabilidade com o parser estruturado, a tabela principal usa a conta normalizada como receita operacional/receita líquida disponível no sistema.

Na BrasilAgro, o resultado bruto e o lucro líquido permanecem expressivos mesmo com custo elevado, indicando que outras linhas da composição da receita e do resultado sustentaram margem alta. Na Pomifrutas, o resultado bruto foi positivo, mas o resultado operacional ficou negativo; o resultado financeiro positivo ajudou a chegar a lucro líquido pequeno.

## Fontes

- DRE BrasilAgro 2021, página 21, base Consolidado.
- DRE Pomifrutas 2021, página 18, base Consolidado.
- Linhas estruturadas da tabela `dre_lines`, extraídas dos PDFs locais.

## Limitações

- A demo não é recomendação financeira, de investimento, contábil, fiscal ou de crédito.
- As empresas têm portes muito diferentes; diferenças absolutas devem ser lidas com cautela.
- A conta de receita da BrasilAgro tem particularidades de apresentação envolvendo receita líquida e valor justo de ativos biológicos/produtos agrícolas.
- A rodada automática local da pergunta completa classificou a consulta como `margin` por causa da palavra “margem” e respondeu apenas BrasilAgro. Isso foi registrado como limitação de roteamento para correção futura, e não como métrica de sucesso.

## Métricas da rodada automática local

Rodada local em 2026-05-19, com resposta determinística e busca híbrida:

| Métrica | Valor |
|---|---:|
| Categoria roteada | margin |
| Contextos recuperados | 9 |
| Faithfulness | 0,4759 |
| Answer relevancy | 0,6000 |
| Context precision | 0,8000 |
| Context recall | 1,0000 |
| Latência | 14.157,20 ms |

## Ganho de produtividade demonstrado

O fluxo reduz a leitura manual das DREs para uma consulta rastreável: recupera páginas, apresenta fontes, calcula margens em Python e explicita limitações. Para a demonstração do AgroTech v1, a demo deve ser apresentada junto da validação manual acima e da limitação de roteamento observada.

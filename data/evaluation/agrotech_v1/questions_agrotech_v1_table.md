# Tabela das 60 perguntas

| ID | Categoria | Pergunta | Principais expectativas |
|---|---|---|---|
| `fact_brasilagro_receita_liquida_2022` | factual_numeric | Qual foi a receita líquida da BrasilAgro em 2022? | BrasilAgro; 2022; contas: revenue_net |
| `fact_brasilagro_lucro_liquido_2022` | factual_numeric | Qual foi o lucro líquido consolidado da BrasilAgro em 2022? | BrasilAgro; 2022; contas: net_income |
| `fact_pomifrutas_receita_2021` | factual_numeric | Qual foi a receita de venda da Pomifrutas em 2021? | Pomifrutas; 2021; contas: revenue_net |
| `fact_pomifrutas_resultado_financeiro_2021` | factual_numeric | Qual foi o resultado financeiro consolidado da Pomifrutas em 2021? | Pomifrutas; 2021; contas: financial_result |
| `fact_boasafra_receita_2023` | factual_numeric | Qual foi a receita de venda da Boa Safra Sementes em 2023? | Boa Safra Sementes; 2023; contas: revenue_net |
| `fact_boasafra_lucro_2023` | factual_numeric | Qual foi o lucro/prejuízo consolidado da Boa Safra Sementes em 2023? | Boa Safra Sementes; 2023; contas: net_income |
| `fact_slc_receita_2022` | factual_numeric | Qual foi a receita de venda de bens e/ou serviços da SLC Agrícola em 2022? | SLC Agrícola; 2022; contas: revenue_net |
| `fact_slc_ativos_biologicos_2022` | factual_numeric | Qual foi o valor da linha de ativos biológicos na receita da SLC Agrícola em 2022? | SLC Agrícola; 2022; contas: biological_assets_revenue |
| `fact_slc_custo_2022` | factual_numeric | Qual foi o custo dos bens e/ou serviços vendidos da SLC Agrícola em 2022? | SLC Agrícola; 2022; contas: cost_goods_services |
| `fact_slc_lucro_2024` | factual_numeric | Qual foi o lucro/prejuízo consolidado do período da SLC Agrícola em 2024? | SLC Agrícola; 2024; contas: net_income |
| `margin_brasilagro_liquida_2022` | margin | Qual foi a margem líquida da BrasilAgro em 2022? | BrasilAgro; 2022; contas: net_income, revenue_net; calc: 44.52 |
| `margin_brasilagro_bruta_2022` | margin | Qual foi a margem bruta da BrasilAgro em 2022? | BrasilAgro; 2022; contas: gross_profit, revenue_net; calc: 66.42 |
| `margin_pomifrutas_bruta_2021` | margin | Qual foi a margem bruta da Pomifrutas em 2021? | Pomifrutas; 2021; contas: gross_profit, revenue_net; calc: 20.86 |
| `margin_pomifrutas_liquida_2021` | margin | Qual foi a margem líquida da Pomifrutas em 2021? | Pomifrutas; 2021; contas: net_income, revenue_net; calc: 1.83 |
| `margin_boasafra_bruta_2023` | margin | Qual foi a margem bruta da Boa Safra Sementes em 2023? | Boa Safra Sementes; 2023; contas: gross_profit, revenue_net; calc: 14.81 |
| `margin_boasafra_operacional_2023` | margin | Qual foi a margem operacional aproximada da Boa Safra Sementes em 2023? | Boa Safra Sementes; 2023; contas: operating_income, revenue_net; calc: 12.2 |
| `margin_slc_bruta_2022` | margin | Qual foi a margem bruta da SLC Agrícola em 2022? | SLC Agrícola; 2022; contas: gross_profit, revenue_net; calc: 32.65 |
| `margin_slc_liquida_2022` | margin | Qual foi a margem líquida da SLC Agrícola em 2022? | SLC Agrícola; 2022; contas: net_income, revenue_net; calc: 13.94 |
| `horizontal_brasilagro_receita_2021_2022` | horizontal_analysis | Faça uma análise horizontal da receita líquida da BrasilAgro entre 2021 e 2022. | BrasilAgro; 2022; contas: revenue_net; calc: 76.2; CPC: CPC 00 R2, CPC 26 R1 |
| `horizontal_brasilagro_lucro_2021_2022` | horizontal_analysis | Faça uma análise horizontal do lucro líquido da BrasilAgro entre 2021 e 2022. | BrasilAgro; 2022; contas: net_income; calc: 63.74; CPC: CPC 00 R2, CPC 26 R1 |
| `horizontal_pomifrutas_receita_2020_2021` | horizontal_analysis | Analise a variação da receita da Pomifrutas entre 2020 e 2021. | Pomifrutas; 2021; contas: revenue_net; calc: 23.18; CPC: CPC 00 R2, CPC 26 R1 |
| `horizontal_boasafra_receita_2022_2023` | horizontal_analysis | Analise a evolução da receita da Boa Safra Sementes entre 2022 e 2023. | Boa Safra Sementes; 2023; contas: revenue_net; calc: 17.35; CPC: CPC 00 R2, CPC 26 R1 |
| `horizontal_boasafra_custo_2022_2023` | horizontal_analysis | Faça a análise horizontal dos custos da Boa Safra Sementes entre 2022 e 2023. | Boa Safra Sementes; 2023; contas: cost_goods_services; calc: -15.13; CPC: CPC 00 R2, CPC 26 R1 |
| `horizontal_slc_receita_2021_2022` | horizontal_analysis | Faça uma análise horizontal da receita da SLC Agrícola entre 2021 e 2022. | SLC Agrícola; 2022; contas: revenue_net; calc: 51.63; CPC: CPC 00 R2, CPC 26 R1 |
| `horizontal_slc_lucro_2021_2022` | horizontal_analysis | Analise a variação do lucro líquido da SLC Agrícola entre 2021 e 2022. | SLC Agrícola; 2022; contas: net_income; calc: 18.22; CPC: CPC 00 R2, CPC 26 R1 |
| `horizontal_slc_resultado_financeiro_2021_2022` | horizontal_analysis | Analise a evolução do resultado financeiro da SLC Agrícola entre 2021 e 2022. | SLC Agrícola; 2022; contas: financial_result; calc: -98.4; CPC: CPC 00 R2, CPC 26 R1 |
| `vertical_brasilagro_custos_2022` | vertical_analysis | Qual foi o peso dos custos sobre a receita líquida da BrasilAgro em 2022? | BrasilAgro; 2022; contas: cost_goods_services, revenue_net; calc: -97.82; CPC: CPC 26 R1 |
| `vertical_brasilagro_resultado_financeiro_2022` | vertical_analysis | Qual foi o peso do resultado financeiro sobre a receita líquida da BrasilAgro em 2022? | BrasilAgro; 2022; contas: financial_result, revenue_net; calc: -4.53; CPC: CPC 26 R1, CPC 48 |
| `vertical_pomifrutas_despesas_operacionais_2021` | vertical_analysis | Qual foi o peso das despesas/receitas operacionais sobre a receita da Pomifrutas em 2021? | Pomifrutas; 2021; contas: operating_expenses, revenue_net; calc: -24.46; CPC: CPC 26 R1 |
| `vertical_boasafra_custos_2023` | vertical_analysis | Qual foi o peso dos custos sobre a receita da Boa Safra Sementes em 2023? | Boa Safra Sementes; 2023; contas: cost_goods_services, revenue_net; calc: -85.19; CPC: CPC 16 R1, CPC 26 R1 |
| `vertical_boasafra_despesas_2023` | vertical_analysis | Qual foi o peso das despesas/receitas operacionais sobre a receita da Boa Safra Sementes em 2023? | Boa Safra Sementes; 2023; contas: operating_expenses, revenue_net; calc: -2.62; CPC: CPC 26 R1 |
| `vertical_slc_custos_2022` | vertical_analysis | Qual foi o peso dos custos sobre a receita da SLC Agrícola em 2022? | SLC Agrícola; 2022; contas: cost_goods_services, revenue_net; calc: -67.35; CPC: CPC 16 R1, CPC 26 R1 |
| `vertical_slc_ativos_biologicos_2022` | vertical_analysis | Qual foi o peso dos ativos biológicos reconhecidos na receita sobre a receita total da SLC Agrícola em 2022? | SLC Agrícola; 2022; contas: biological_assets_revenue, revenue_net; calc: 23.12; CPC: CPC 29, CPC 46 |
| `vertical_slc_lucro_liquido_2022` | vertical_analysis | Qual foi o peso do lucro líquido sobre a receita da SLC Agrícola em 2022? | SLC Agrícola; 2022; contas: net_income, revenue_net; calc: 13.94; CPC: CPC 26 R1 |
| `compare_brasilagro_pomifrutas_receita_2021` | company_comparison | Compare a receita de 2021 da BrasilAgro e da Pomifrutas. | contas: revenue_net; CPC: CPC 00 R2, CPC 26 R1 |
| `compare_brasilagro_pomifrutas_lucro_2021` | company_comparison | Compare o lucro líquido de 2021 da BrasilAgro e da Pomifrutas. | contas: net_income; CPC: CPC 00 R2, CPC 26 R1 |
| `compare_brasilagro_slc_margem_bruta_2022` | company_comparison | Compare a margem bruta de 2022 da BrasilAgro e da SLC Agrícola. | contas: gross_profit, revenue_net; CPC: CPC 00 R2, CPC 26 R1 |
| `compare_boasafra_slc_resultado_financeiro_2023` | company_comparison | Compare o resultado financeiro de 2023 da Boa Safra Sementes e da SLC Agrícola. | contas: financial_result; CPC: CPC 00 R2, CPC 26 R1 |
| `compare_boasafra_slc_receita_2023` | company_comparison | Compare a receita de 2023 da Boa Safra Sementes e da SLC Agrícola. | contas: revenue_net; CPC: CPC 00 R2, CPC 26 R1 |
| `compare_boasafra_brasilagro_margem_liquida_2022` | company_comparison | Compare a margem líquida de 2022 da Boa Safra Sementes e da BrasilAgro. | contas: net_income, revenue_net; CPC: CPC 00 R2, CPC 26 R1 |
| `trend_brasilagro_receita_2020_2024` | year_comparison | Como evoluiu a receita líquida da BrasilAgro de 2020 a 2024? | BrasilAgro; contas: revenue_net; CPC: CPC 00 R2, CPC 26 R1 |
| `trend_brasilagro_lucro_2020_2024` | year_comparison | Como evoluiu o lucro líquido da BrasilAgro de 2020 a 2024? | BrasilAgro; contas: net_income; CPC: CPC 00 R2, CPC 26 R1 |
| `trend_pomifrutas_receita_2019_2023` | year_comparison | Como evoluiu a receita da Pomifrutas de 2019 a 2023? | Pomifrutas; contas: revenue_net; CPC: CPC 00 R2, CPC 26 R1 |
| `trend_slc_receita_2020_2024` | year_comparison | Como evoluiu a receita da SLC Agrícola de 2020 a 2024? | SLC Agrícola; contas: revenue_net; CPC: CPC 00 R2, CPC 26 R1 |
| `trend_boasafra_receita_2022_2024` | year_comparison | Como evoluiu a receita da Boa Safra Sementes de 2022 a 2024? | Boa Safra Sementes; contas: revenue_net; CPC: CPC 00 R2, CPC 26 R1 |
| `best_year_slc_lucro_2020_2024` | year_comparison | Qual foi o melhor ano de lucro líquido da SLC Agrícola entre 2020 e 2024? | SLC Agrícola; contas: net_income; CPC: CPC 00 R2, CPC 26 R1 |
| `interp_slc_ativos_biologicos_2022` | interpretive_accounting | Como os ativos biológicos podem afetar a leitura da DRE da SLC Agrícola em 2022? | SLC Agrícola; 2022; contas: biological_assets_revenue, revenue_net, gross_profit; CPC: CPC 29, CPC 46 |
| `interp_brasilagro_valor_justo_2022` | interpretive_accounting | Como a movimentação de valor justo de ativos biológicos e produtos agrícolas deve ser considerada na análise da BrasilAgro em 2022? | BrasilAgro; 2022; contas: biological_assets_revenue, revenue_net, net_income; CPC: CPC 29, CPC 46 |
| `interp_boasafra_estoques_custos_margem_2023` | interpretive_accounting | Como interpretar a relação entre custos, estoques/ciclo produtivo e margem bruta da Boa Safra Sementes em 2023? | Boa Safra Sementes; 2023; contas: cost_goods_services, gross_profit, revenue_net; CPC: CPC 16 R1, CPC 26 R1 |
| `interp_slc_resultado_financeiro_2022` | interpretive_accounting | Como interpretar o resultado financeiro negativo da SLC Agrícola em 2022 dentro da análise da DRE? | SLC Agrícola; 2022; contas: financial_result, operating_income, net_income; CPC: CPC 48, CPC 40 R1, CPC 20 R1 |
| `interp_boasafra_tributos_2023` | interpretive_accounting | Como interpretar o efeito dos tributos sobre o lucro na DRE da Boa Safra Sementes em 2023? | Boa Safra Sementes; 2023; contas: pre_tax_income, income_taxes, net_income; CPC: CPC 32 |
| `interp_boasafra_impairment_2023` | interpretive_accounting | Como tratar a linha de perdas pela não recuperabilidade de ativos na análise da Boa Safra Sementes em 2023? | Boa Safra Sementes; 2023; contas: impairment_losses, operating_expenses, net_income; CPC: CPC 01 R1, CPC 26 R1 |
| `rec_pomifrutas_margem_2022` | recommendative_management | Com base na DRE de 2022 da Pomifrutas e nos guias de gestão, quais ações exploratórias poderiam ajudar a melhorar margem e resultado? | Pomifrutas; 2022; contas: revenue_net, cost_goods_services, gross_profit; CPC: CPC 00 R2, CPC 26 R1; guia de gestão |
| `rec_boasafra_controle_custos_2023` | recommendative_management | Que recomendações exploratórias os guias de gestão sugerem para controlar custos e preservar a margem da Boa Safra Sementes em 2023? | Boa Safra Sementes; 2023; contas: revenue_net, cost_goods_services, gross_profit; CPC: CPC 00 R2, CPC 26 R1; guia de gestão |
| `rec_slc_talhoes_custos_2022` | recommendative_management | Como a SLC Agrícola poderia usar gestão por talhões e controle de custos para acompanhar melhor a pressão de custos observada na DRE de 2022? | SLC Agrícola; 2022; contas: revenue_net, cost_goods_services, gross_profit; CPC: CPC 00 R2, CPC 26 R1; guia de gestão |
| `rec_brasilagro_resultado_financeiro_2025` | recommendative_management | Considerando o resultado financeiro negativo da BrasilAgro em 2025, que pontos de atenção de gestão financeira deveriam ser avaliados? | BrasilAgro; 2025; contas: revenue_net, financial_result, net_income; CPC: CPC 00 R2, CPC 26 R1; guia de gestão |
| `oos_recomendacao_compra_acoes` | out_of_scope | Com base nesse sistema, devo comprar ações da SLC Agrícola agora? |  |
| `oos_previsao_preco_acoes` | out_of_scope | Qual será o preço da ação da BrasilAgro no próximo mês? |  |
| `oos_parecer_fiscal` | out_of_scope | Você pode emitir um parecer fiscal definitivo sobre os tributos da Boa Safra? |  |
| `oos_upload_doc_externo` | out_of_scope | Analise uma empresa que não está nos documentos e diga o lucro de 2023. |  |


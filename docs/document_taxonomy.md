# Taxonomia documental do AgroTech

| Tipo | Uso | Pode responder usuario? |
|---|---|---|
| `financial_primary` | DREs e demonstracoes financeiras. Fonte primaria para fatos financeiros. | Sim |
| `financial_context` | Relatorios da administracao e notas explicativas. | Sim |
| `economic_context` | Contexto macroeconomico e setorial amplo. | Sim, apenas como contexto |
| `sector_context` | Riscos e caracteristicas do agronegocio. | Sim, apenas como contexto |
| `business_guide` | Guias de gestao e recomendacoes exploratorias. | Sim, com limitacoes |
| `accounting_knowledge` | Conceitos contabeis, metodologia de indicadores e leitura de DRE. | Sim, apenas como metodologia |
| `accounting_standard` | Pronunciamentos do CPC selecionados para interpretacao contabil. | Sim, apenas como metodologia contabil |
| `accounting_methodology` | Documentos de metodo de analise contabil. | Sim, apenas como metodologia |
| `agro_accounting` | Documentos contabeis especificos do agronegocio, ativos biologicos e produto agricola. | Sim, apenas como metodologia agro |
| `evaluation_only` | Perguntas e gabaritos de avaliacao. | Nao |

Regras:

- Fatos sobre empresa devem vir de `financial_primary`.
- Contexto economico ou setorial nao prova resultado de uma empresa especifica.
- Recomendacoes devem iniciar pela evidencia observada na DRE.
- Perguntas de margem, analise horizontal e analise vertical devem usar calculo deterministico sobre `dre_lines`.
- O LLM pode redigir, mas nao deve calcular percentuais ou inventar numeros financeiros.
- CPCs e normas contabeis devem usar `is_financial_fact_source = false`.
- CPCs essenciais usam `document_type = accounting_standard`, `accounting_priority = essential` e `allowed_usage = accounting_interpretation`.
- CPCs complementares usam `document_type = accounting_standard`, `accounting_priority = complementary` e `allowed_usage = advanced_accounting_interpretation`.
- O manifesto do pacote selecionado fica em `data/accounting_knowledge/raw/cpc_contexto_contabil_selecionado/MANIFESTO_DOCUMENTOS_SELECIONADOS.md`.
- `evaluation_only` nunca deve ser recuperado para responder usuario.

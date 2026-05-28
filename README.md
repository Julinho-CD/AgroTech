# AgroTech

AgroTech é uma aplicação web para análise comparativa de DREs do agronegócio com IA generativa, RAG, dados estruturados e métricas de avaliação. O projeto nasceu de um desafio PwC/Fatec e foi evoluído para apoiar a consulta de DREs, recuperação de documentos de contexto, cálculo de indicadores contábeis em Python, geração de respostas com fontes rastreáveis e avaliação da qualidade das respostas.

Este repositório também foi organizado para apresentação técnica em GitHub, currículo, entrevistas e portfólio, mas a identidade principal do projeto é a de uma solução acadêmica aplicada para análise de demonstrações financeiras do agronegócio.

## Relação com o desafio PwC/Fatec

O desafio propunha o uso de IA generativa para aumentar produtividade na análise comparativa de DREs. O setor escolhido foi agronegócio/CNAE 01, com uma demonstração principal construída em torno da comparação entre empresas do setor, especialmente BrasilAgro e Pomifrutas.

A versão atual ampliou o recorte inicial para incluir múltiplas empresas, múltiplos anos, dados estruturados, RAG, documentos de contexto, métricas e avaliação sistemática. A solução responde ao desafio com:

- ingestão de DREs;
- extração de dados financeiros;
- cálculo determinístico de indicadores;
- resposta em chat;
- fontes rastreáveis;
- métricas para avaliar a confiabilidade das respostas.

O ganho de produtividade está em reduzir o esforço manual de localizar contas nas DREs, comparar empresas, calcular indicadores e consultar documentos de suporte. Em vez de depender apenas da leitura manual de PDFs, o usuário pode fazer perguntas em linguagem natural e receber uma resposta estruturada com valores, cálculos, fontes e limitações.

Este repositório documenta uma solução acadêmica desenvolvida a partir de um desafio PwC/Fatec. O projeto não representa um produto oficial da PwC.

O material original do desafio está disponível em `docs/challenge/`, quando permitido pelo contexto acadêmico do projeto.

## Por que Azure não foi usado nesta versão

Embora o desafio mencionasse o uso de Azure, a equipe tentou criar um ambiente de desenvolvimento utilizando contas estudantis. Durante esse processo, havia uma etapa de avaliação/aprovação do uso pretendido do ambiente Azure, mas a equipe não recebeu retorno em tempo hábil para concluir o desenvolvimento nessa plataforma. Por isso, a primeira versão foi implementada com uma stack própria baseada em HTML, CSS, JavaScript e Flask, mantendo o foco na entrega funcional do desafio.

A versão atual mantém a arquitetura modular, separando frontend, backend, ingestão, banco, recuperação, geração de respostas e avaliação. Isso permite que, no futuro, componentes do projeto sejam migrados para um ambiente de nuvem, incluindo Azure, caso haja necessidade de deploy gerenciado, armazenamento escalável ou serviços administrados.

## Escopo da versão atual

Empresas e DREs utilizadas no recorte de avaliação:

| Empresa | Anos | PDFs |
|---|---:|---:|
| Boa Safra | 2019-2025 | 7 |
| BrasilAgro | 2020-2025 | 6 |
| Pomifrutas | 2019-2023 | 5 |
| SLC Agrícola | 2019-2025 | 7 |

Fontes contextuais usadas:

- CPCs selecionados para análise de DRE e interpretação contábil;
- guias de gestão financeira do agronegócio;
- contextos macroeconômicos e setoriais curados.

Fora do escopo:

- recomendação financeira, contábil, fiscal ou de investimento;
- uso de CPCs, guias ou contexto econômico como fonte de valores financeiros das empresas;
- garantia absoluta de ausência de alucinação;
- substituição de revisão contábil humana.

## Origem dos dados e documentos utilizados

O projeto foi desenhado para empresas do agronegócio, considerando o escopo do desafio, o setor CNAE escolhido e documentos de suporte específicos para gestão rural, custos, ativos biológicos, estoques agrícolas e interpretação contábil aplicada ao setor.

### DREs das empresas

As DREs foram baixadas manualmente no sistema CVM RAD/ENET:

```text
https://www.rad.cvm.gov.br/ENET/frmConsultaExternaCVM.aspx
```

Processo de replicação:

1. Acessar o sistema CVM RAD/ENET.
2. Preencher o campo “Empresa” com o nome da companhia desejada.
3. Em “Categoria”, selecionar “DFP — Demonstrações Financeiras Padronizadas”.
4. Filtrar o período.
5. Baixar o documento.
6. Inserir os PDFs na pasta esperada do projeto.
7. Rodar os scripts de ingestão e geração de embeddings.

As empresas foram escolhidas com base no setor/CNAE do desafio, buscando diversidade de porte, perfil operacional e disponibilidade de DFPs.

Os PDFs brutos não precisam necessariamente ser versionados no GitHub. Para replicação, o README documenta as fontes e o processo de download.

### Guias de negócio do agronegócio

Os guias de negócio foram usados porque o projeto é sob medida para empresas do agronegócio. Eles apoiam recomendações gerenciais, análise de custos, viabilidade, gestão rural, eficiência operacional e rentabilidade, ajudando o assistente a evitar recomendações genéricas.

Esses guias não são fonte de valores financeiros das empresas. Eles funcionam como apoio contextual e recomendativo.

### Documentos do CPC

Os documentos do Comitê de Pronunciamentos Contábeis foram usados porque fornecem base contábil e metodológica para interpretar demonstrações financeiras. Eles ajudam em temas relevantes ao agronegócio, como ativos biológicos, estoques agrícolas, valor justo, receita, arrendamentos, instrumentos financeiros e redução ao valor recuperável.

Os CPCs ajudam a separar fatos financeiros de interpretação contábil, mas não são fonte de valores financeiros das empresas.

| Fonte | Papel no projeto | O que pode responder | O que não pode responder |
|---|---|---|---|
| DREs | Fonte primária financeira | Valores, contas, margens, comparações | Recomendações gerenciais isoladas |
| Guias de gestão | Apoio gerencial | Boas práticas e recomendações exploratórias | Valores das empresas |
| CPCs | Base contábil/metodológica | Conceitos e interpretação contábil | Números das empresas |
| Contexto econômico/setorial | Contextualização externa | Tendências e ambiente setorial | Prova direta de desempenho da empresa |

Mais detalhes estão em `docs/data_sources.md`.

## Arquitetura

```text
PDFs/Markdown
  -> extração página a página
  -> classificação documental
  -> chunks com metadados
  -> parser estruturado de DRE
  -> linhas contábeis em dre_lines
  -> embeddings BAAI/bge-m3
  -> PostgreSQL + pgvector
  -> roteador de perguntas
  -> busca híbrida
  -> cálculos contábeis em Python
  -> resposta com evidências, fontes, limitações e métricas
```

Componentes principais:

- `SITE/agrotech/documents.py`: catálogo local de DREs;
- `SITE/agrotech/ingestion/`: extração, limpeza, chunks e parser;
- `SITE/agrotech/accounting/`: normalização de contas e cálculos;
- `SITE/agrotech/rag/`: roteamento, recuperação, prompt e resposta;
- `SITE/agrotech/evaluation/`: métricas e avaliação;
- `scripts/`: ingestão, embeddings, banco e avaliação.

## Taxonomia de fontes

| Tipo | Uso |
|---|---|
| `financial_primary` | DREs e demonstrações financeiras; fonte primária para valores. |
| `financial_context` | Relatórios e notas; apoio interpretativo financeiro. |
| `accounting_standard` | CPCs; metodologia contábil, nunca fonte de valor financeiro de empresa. |
| `business_guide` | Guias de gestão; apoio recomendativo cauteloso. |
| `economic_context` | Contexto macro; não prova fatos de empresa. |
| `sector_context` | Contexto setorial do agronegócio. |
| `evaluation_only` | Gabaritos e datasets; nunca entram no retriever. |

Detalhes: `docs/document_taxonomy.md`.

## Como rodar

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
docker compose up -d
python scripts\init_db.py
python scripts\ingest_dres.py
python scripts\ingest_context_docs.py
python scripts\ingest_accounting_knowledge.py
python scripts\generate_embeddings.py --model BAAI/bge-m3 --version v1
python run_agrotech.py
```

Acesse:

```text
http://127.0.0.1:5000/agrotech
```

Rotas úteis:

- `/agrotech`: chat com filtros, fontes, métricas e feedback;
- `/guia`: catálogo de documentos;
- `/perfil`: histórico persistido;
- `/sobre`: página com contexto do projeto, arquitetura, fontes e limitações.

## Como reproduzir o projeto

1. Clonar o repositório.
2. Criar ambiente virtual com `python -m venv .venv`.
3. Ativar o ambiente com `.venv\Scripts\activate`.
4. Instalar dependências com `pip install -r requirements.txt`.
5. Configurar variáveis a partir de `.env.example`, se necessário.
6. Baixar DREs no RAD/ENET da CVM.
7. Baixar documentos de contexto nas fontes oficiais indicadas nesta documentação.
8. Colocar PDFs e documentos nas pastas esperadas: `DREs/`, `data/business_guides/raw/`, `data/accounting_knowledge/raw/` e `data/context/`.
9. Rodar `docker compose up -d`.
10. Rodar `python scripts\init_db.py`.
11. Rodar `python scripts\ingest_dres.py`.
12. Rodar `python scripts\ingest_context_docs.py`.
13. Rodar `python scripts\ingest_accounting_knowledge.py`.
14. Rodar `python scripts\generate_embeddings.py --model BAAI/bge-m3 --version v1`.
15. Rodar a aplicação com `python run_agrotech.py`.
16. Acessar `http://127.0.0.1:5000/agrotech`.
17. Rodar testes com `pytest -q`.
18. Rodar avaliação com `python scripts\run_evaluation.py --dataset data/evaluation/questions_agrotech_v1.json --report docs/evaluation_report_v1.md --results docs/results/agrotech_v1_results.json`.

O histórico fica no PostgreSQL quando o banco está disponível. Em desenvolvimento, também há fallback local em `SITE/files/json/agrotech_history.json`, arquivo ignorado no Git por poder conter perguntas e respostas locais.

## Demo PwC/Fatec

Arquivo: `docs/demo_pwc.md`.

Resumo da demo validada manualmente, valores em R$ mil:

| Indicador | BrasilAgro 2021 | Pomifrutas 2021 |
|---|---:|---:|
| Receita usada na análise | 662.952 | 15.696 |
| Custos | -729.145 | -12.422 |
| Resultado bruto | 491.524 | 3.274 |
| Margem bruta | 74,14% | 20,86% |
| Resultado financeiro | -95.988 | 546 |
| Lucro/prejuízo | 317.646 | 288 |
| Margem líquida | 47,91% | 1,83% |

Limitação importante: a pergunta completa da demo foi roteada automaticamente como `margin` por conter a palavra “margem”, e não como comparação ampla entre empresas. A resposta validada no arquivo de demo usa as linhas estruturadas da DRE e registra essa limitação como backlog.

## Dataset AgroTech v1

Dataset executável:

```text
data/evaluation/questions_agrotech_v1.json
```

Materiais auxiliares:

```text
data/evaluation/agrotech_v1/
```

Distribuição:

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

## Avaliação, métricas e mitigação de alucinação

O desafio original pedia cuidados para reduzir alucinações do modelo. Nesta versão, isso foi tratado por três estratégias principais: cálculo determinístico em Python, recuperação de fontes rastreáveis e avaliação em dataset curado.

Cálculos financeiros não são deixados para o LLM. O sistema calcula indicadores a partir das linhas estruturadas da DRE, e as respostas citam fontes e páginas quando disponíveis. As métricas avaliam se o sistema recupera a fonte correta, usa o ano correto, usa a empresa correta, calcula corretamente, cita as fontes, evita fontes inadequadas, como CPC para valores financeiros, e recusa perguntas fora do escopo.

As métricas não garantem ausência total de alucinação, mas reduzem significativamente o risco de respostas inventadas dentro do escopo avaliado, especialmente porque valores e cálculos vêm de dados estruturados e não de geração livre do modelo. Em outras palavras, as métricas e a rastreabilidade reduzem o risco de respostas inventadas dentro do escopo avaliado.

Rodar avaliação:

```powershell
python scripts\run_evaluation.py --dataset data/evaluation/questions_agrotech_v1.json --report docs/evaluation_report_v1.md --results docs/results/agrotech_v1_results.json
```

Relatório e resultado versionáveis:

```text
docs/evaluation_report_v1.md
docs/results/agrotech_v1_results.json
```

Os resultados principais documentados correspondem à rodada validada com PostgreSQL/pgvector e documentos ingeridos. Se o banco não estiver disponível, o script usa fallback local para permitir smoke test do fluxo, mas essa execução pode gerar métricas inferiores e não substitui a rodada validada.

### Métricas de precisão financeira

| Métrica | Valor |
|---|---:|
| Numeric accuracy | 1,0000 |
| Calculation accuracy | 1,0000 |
| Source accuracy | 1,0000 |
| Period accuracy | 1,0000 |
| Account mapping accuracy | 0,8542 |

### Métricas de recuperação e fontes

| Métrica | Valor |
|---|---:|
| Context precision | 0,8619 |
| Financial context recall | 0,8869 |
| Structured evidence recall | 0,6622 |
| CPC recall | 0,7222 |
| Business guide recall | 1,0000 |
| Citation coverage | 1,0000 |

### Métricas de resposta

| Métrica | Valor |
|---|---:|
| Section completeness | 0,9310 |
| Refusal accuracy | 1,0000 |
| Unsupported claim rate | 0,1551 |

### Pontos em melhoria

- Account mapping accuracy;
- CPC usage accuracy;
- Unsupported claim rate;
- perguntas compostas;
- roteamento de comparações multi-conta.

As métricas são evidência de avaliação sistemática, não prova absoluta de correção.

## LLM local opcional

Por padrão, o projeto usa resposta determinística/extrativa para ser reproduzível. Para usar Ollama:

```powershell
ollama pull llama3.2:3b
$env:AGROTECH_LLM_PROVIDER="ollama"
$env:AGROTECH_LLM_MODEL="llama3.2:3b"
python run_agrotech.py
```

## Autoria e créditos

Este projeto foi desenvolvido em equipe no contexto do desafio PwC/Fatec e posteriormente evoluído para uma versão mais robusta, com RAG, dados estruturados, avaliação e documentação técnica.

Júlio César Assunção de França Filho contribuiu com a estruturação da abordagem, arquitetura RAG, avaliação, criação do dataset de avaliação, documentação, versionamento e consolidação técnica.

Guilherme José, usuário GitHub `ghzerra`, contribuiu com o desenvolvimento do site/plataforma, apoio na arquitetura RAG, documentação e construção da base inicial do projeto no contexto do desafio PwC/Fatec.

Veja também `CONTRIBUTORS.md`.

## Testes

```powershell
pytest -q
```

Auditoria local anterior:

```text
62 passed
```

## Limitações

- Projeto acadêmico aplicado, desenvolvido a partir de um desafio PwC/Fatec. Não representa produto oficial da PwC e não deve ser usado como recomendação financeira, contábil, fiscal ou de investimento.
- A qualidade das respostas depende dos documentos ingeridos.
- As métricas são baseadas em dataset curado e heurísticas determinísticas.
- Modelos locais podem variar conforme hardware, versão de dependência e configuração.
- Algumas respostas são análises exploratórias e exigem revisão humana.
- Contextos econômicos, CPCs e guias não provam valores financeiros das empresas.
- Algumas perguntas compostas ainda sofrem com roteamento imperfeito, especialmente quando combinam comparação, margem e várias contas.
- A avaliação usa métricas determinísticas e heurísticas; não substitui revisão contábil manual.
- Os gabaritos do dataset AgroTech v1 devem passar por revisão manual amostral antes de uso público como benchmark.
- O ambiente local pode ter drift de dependências; `requirements.txt` registra a intenção de versões do projeto.

## Backlog

- Deploy público.
- GitHub Actions.
- Dataset maior.
- Avaliação humana.
- LLM-as-judge opcional.
- Comparação de modelos.
- Melhorias em reranking.
- Dashboard avançado.
- Autenticação opcional.
- Melhorar roteamento de perguntas compostas da demo PwC/Fatec.
- Suportar comparações multi-conta em uma única resposta automática.
- Revisar manualmente casos `wrong_account`, `wrong_denominator` e `wrong_document_type`.
- Congelar tag `v1.0` após revisão manual dos gabaritos críticos.
- Planejar uma versão futura em Azure somente depois da estabilização local.

## Documentação complementar

- `docs/data_sources.md`: fontes dos dados e processo de replicação.
- `docs/github_publication_checklist.md`: checklist de publicação.
- `docs/reports/`: documentos técnicos e relatórios de planejamento.
- `docs/results/`: resultados finais de avaliação que podem ser versionados.
- `docs/challenge/`: material do desafio, quando permitido pelo contexto acadêmico.

## Publicação no GitHub

Não faça push sem revisar o conteúdo que será versionado. Antes do commit, confirme:

- não há `.env`;
- não há credenciais;
- não há logs;
- não há caches;
- não há ZIPs grandes;
- README está atualizado;
- `CONTRIBUTORS.md` existe e está em UTF-8;
- `ghzerra` está creditado;
- testes principais passam ou falhas estão documentadas.

Commit sugerido:

```powershell
git commit -m "chore: prepare AgroTech repository for GitHub publication" -m "Co-authored-by: ghzerra <guilhermejose92@gmail.com>"
```

Depois do commit, configure o remoto apenas quando a URL estiver definida:

```powershell
git branch -M main
git remote add origin <URL_DO_REPOSITORIO>
git push -u origin main
```

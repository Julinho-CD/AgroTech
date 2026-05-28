# Relatório 2 — AgroTech RAG: Nível 2 — Portfólio intermediário

## Visão geral executiva

Este relatório orienta o **Nível 2 — Portfólio intermediário** do AgroTech. Ele deve ser iniciado somente depois que o MVP funcional estiver rodando com DREs, PostgreSQL, pgvector, busca vetorial, resposta com fontes e testes mínimos.

O objetivo deste nível é transformar o MVP em um projeto mais forte para GitHub, LinkedIn, currículo e entrevistas. A versão intermediária deve melhorar a qualidade das respostas, incluir documentos contextuais com curadoria, exibir melhor as fontes, registrar histórico, implementar métricas básicas e preparar uma demo pública ou reproduzível.

```text
MVP funcional → fontes melhores → documentos contextuais → métricas básicas → interface mais clara → documentação de portfólio
```

## Decisão sobre dividir o relatório em três níveis

A divisão em três relatórios evita que o projeto intermediário tente resolver problemas avançados antes de consolidar o produto. Neste nível, o foco é qualidade e apresentação, não otimização extrema.

| Nível anterior | Este nível | Próximo nível |
|---|---|---|
| Fazer o RAG funcionar com DREs | Melhorar qualidade, fontes e avaliação básica | Otimizar, comparar modelos e robustecer avaliação |

📌 **Decisão técnica importante:** o Nível 2 deve ser a versão principal para portfólio. Ele precisa parecer finalizado, mesmo que o Nível 3 ainda exista como evolução futura.

## Convenções usadas nos relatórios

| Símbolo | Significado |
|---|---|
| ✅ | Recomendado |
| ⚠️ | Atenção ou risco |
| ❌ | Evitar |
| 📌 | Decisão técnica importante |
| 🧪 | Validação ou teste |
| 🧱 | Componente arquitetural |
| 🤖 | Tarefa recomendada para Codex |

| Termo | Significado no projeto |
|---|---|
| DRE | Demonstração do Resultado do Exercício |
| RAG | Retrieval-Augmented Generation |
| Chunk | Trecho textual extraído de um documento |
| Embedding | Vetor semântico usado para busca |
| pgvector | Extensão do PostgreSQL para busca vetorial |
| Faithfulness | Métrica de aderência da resposta às fontes |
| Context Precision | Métrica de qualidade dos trechos recuperados |
| Context Recall | Métrica de cobertura dos trechos relevantes |
| Reranking | Reordenação dos trechos recuperados por relevância |

### Regra de ouro

Cada nível deve ser concluído, testado, documentado e versionado antes de avançar para o próximo. O projeto deve evoluir por **fases pequenas**, com commits claros e critérios de aceite verificáveis.


---

## 1. Objetivo do Nível 2

### Objetivo da seção

Definir o que muda em relação ao MVP e quais entregas tornam o projeto mais forte como portfólio.

### Explicação técnica

Depois que o RAG mínimo funciona, a principal tarefa é melhorar a confiabilidade e a experiência. Isso envolve:

- adicionar fontes contextuais com metadados;
- diferenciar fatos financeiros de recomendações;
- criar dataset inicial de perguntas;
- implementar métricas básicas de avaliação;
- melhorar a interface de fontes e trechos;
- documentar arquitetura, resultados e limitações.

### Entregas esperadas

- [ ] DREs ingeridas e funcionando.
- [ ] Pequeno conjunto de documentos econômicos/setoriais curados.
- [ ] Pequeno conjunto de guias de negócio do agronegócio.
- [ ] Taxonomia de documentos.
- [ ] RAG com recuperação por tipo de fonte.
- [ ] Métricas básicas: faithfulness, answer relevancy, context precision e context recall quando houver gabarito.
- [ ] Histórico de perguntas e respostas em PostgreSQL.
- [ ] Feedback simples do usuário.
- [ ] README completo com prints, arquitetura, exemplos e limitações.
- [ ] Demo local bem documentada ou deploy simples.

---

## 2. Estratégia de modelos para o Nível 2

### Recomendação principal

| Componente | Modelo recomendado | Justificativa |
|---|---|---|
| Embeddings | `BAAI/bge-m3` ou manter `intfloat/multilingual-e5-small` | `bge-m3` tende a oferecer mais qualidade multilíngue; manter E5 é válido se o MVP já estiver estável |
| Resposta | `qwen3:4b` + teste com `gemma3:4b` | Comparação leve para avaliar qualidade sem pesar demais |
| Estratégia | Mais qualidade sem pesar demais | Permite demonstrar comparação técnica controlada |

### Critério para trocar o embedding

Não trocar o embedding apenas por parecer “melhor”. A troca deve ser justificada por avaliação:

| Situação | Decisão recomendada |
|---|---|
| `multilingual-e5-small` recupera bem DREs e filtros funcionam | Manter para evitar retrabalho |
| Recuperação está fraca em português ou documentos contextuais | Testar `BAAI/bge-m3` |
| Banco já tem muitos embeddings E5 | Criar versão de embedding por modelo, não sobrescrever sem controle |
| Quer comparar resultados no README | Rodar avaliação A/B com perguntas fixas |

### Comparação de modelos de resposta

A comparação entre `qwen3:4b` e `gemma3:4b` deve ser controlada:

- mesmo conjunto de perguntas;
- mesmos chunks recuperados;
- mesmo prompt base;
- mesma temperatura ou configuração próxima;
- avaliação manual e automática simples.

❌ **Evitar:** trocar modelo e prompt ao mesmo tempo, pois isso impede saber o que melhorou.

---

## 3. Inclusão de documentos econômicos e guias de negócio

### Objetivo da seção

Adicionar fontes contextuais sem transformar o sistema em um chatbot genérico de documentos.

### Taxonomia recomendada

| Tipo de documento | Papel no sistema | Uso permitido |
|---|---|---|
| `financial_primary` | DREs e demonstrações financeiras | Fatos financeiros |
| `financial_context` | Relatórios da administração/notas | Interpretação da empresa |
| `economic_context` | Relatórios macro/setoriais | Contextualização |
| `sector_context` | Materiais do agronegócio | Cenário e riscos setoriais |
| `business_guide` | Guias de gestão | Recomendações exploratórias |
| `evaluation_only` | Perguntas/gabaritos | Nunca responder usuário |

### Regra de recuperação por tipo de pergunta

| Tipo de pergunta | Fonte principal | Fonte complementar |
|---|---|---|
| Factual financeira | DRE | Nenhuma ou notas financeiras |
| Comparativa | DREs equivalentes | Relatórios da administração |
| Interpretativa | DRE | Contexto econômico/setorial |
| Recomendativa | DRE | Guias de negócio + contexto setorial |
| Fora do escopo | Nenhuma | Resposta limitada |

### Risco principal

⚠️ O maior risco é o assistente usar documento econômico para afirmar algo sobre uma empresa específica sem evidência na DRE. Para evitar isso, a resposta deve separar:

```text
Fato financeiro observado na DRE
→ Contexto externo possível
→ Hipótese ou recomendação cautelosa
→ Limitação explícita
```

---

## 4. Estratégia RAG intermediária

### Diagrama do fluxo intermediário

```mermaid
flowchart TD
    A[Pergunta] --> B[Roteador de pergunta]
    B --> C{Categoria}
    C -->|Factual| D[Buscar DREs]
    C -->|Comparativa| E[Buscar DREs equivalentes]
    C -->|Interpretativa| F[Buscar DREs + contexto]
    C -->|Recomendativa| G[Buscar DREs + guias]
    D --> H[Retriever pgvector]
    E --> H
    F --> H
    G --> H
    H --> I[Chunks com metadados]
    I --> J[Prompt Builder]
    J --> K[LLM]
    K --> L[Resposta com fontes]
    L --> M[Avaliação básica]
    M --> N[Histórico e feedback]
```

### Componentes novos em relação ao MVP

| Componente | Função | Prioridade |
|---|---|---|
| `question_router.py` | Classificar pergunta | Alta |
| `document_classifier.py` | Classificar documentos | Alta |
| `evaluation_service.py` | Calcular métricas básicas | Alta |
| `feedback_service.py` | Registrar feedback | Média |
| `docs/example_questions.md` | Guiar demo | Alta |
| `data/evaluation/` | Base de perguntas | Alta |

### Regras de resposta intermediária

- Toda resposta factual deve citar fonte financeira.
- Recomendações devem começar pela evidência observada na DRE.
- Documentos contextuais devem ser identificados como contexto, não como prova direta.
- A interface deve exibir trechos recuperados.
- Perguntas fora do escopo devem ser limitadas.

---

## 5. Métricas básicas de avaliação

### Objetivo da seção

Implementar avaliação suficiente para diferenciar o projeto de um chatbot comum, sem ainda entrar em avaliação robusta avançada.

### Métricas recomendadas no Nível 2

| Métrica | Prioridade | Como usar |
|---|---|---|
| Faithfulness | Alta | Avaliar se a resposta está apoiada nas fontes |
| Answer Relevancy | Alta | Avaliar se a resposta responde à pergunta |
| Context Precision | Alta | Avaliar se os chunks recuperados são úteis |
| Context Recall | Média | Usar quando houver fonte esperada anotada |
| Acurácia numérica manual | Alta | Conferir perguntas factuais com valores |
| Latência | Média | Medir experiência de uso |
| Feedback do usuário | Média | Avaliação qualitativa simples |

### Fluxo de avaliação

```mermaid
flowchart TD
    A[Dataset de perguntas] --> B[Executar RAG]
    B --> C[Salvar resposta e fontes]
    C --> D[Calcular métricas automáticas]
    C --> E[Revisão manual de amostra]
    D --> F[Relatório de avaliação]
    E --> F
    F --> G[Ajustar prompt, chunking ou retriever]
```

### Dataset inicial de avaliação

| Categoria | Quantidade sugerida |
|---|---:|
| Factual sobre DRE | 10 |
| Comparativa entre anos | 8 |
| Comparativa entre empresas | 6 |
| Receita, custos e lucro | 8 |
| Interpretativa | 6 |
| Recomendativa | 6 |
| Fora do escopo | 6 |

📌 **Decisão técnica importante:** no Nível 2, as métricas devem orientar melhorias, não servir como promessa de precisão financeira absoluta.

---

## 6. Interface e experiência de portfólio

### Objetivo da seção

Melhorar a interface para que o projeto seja demonstrável e compreensível para recrutadores.

### Funcionalidades recomendadas

| Funcionalidade | Prioridade | Observação |
|---|---|---|
| Chat com fontes visíveis | Alta | Essencial para confiança |
| Lista de documentos | Alta | Mostra base documental |
| Filtros por empresa/ano | Alta | Demonstra controle do RAG |
| Trechos recuperados | Alta | Facilita auditoria |
| Métricas por resposta | Média | Bom diferencial técnico |
| Histórico | Média | Mostra persistência no banco |
| Feedback | Média | Útil para avaliação qualitativa |
| Página “Sobre o projeto” | Alta | Explica valor de portfólio |

### Layout recomendado para resposta

```markdown
### Resposta
Texto da resposta.

### Evidências financeiras
- BrasilAgro, DRE 2022, página X, seção Y.

### Contexto usado
- Relatório setorial, 2023, seção Z.

### Limitações
A resposta considera apenas os documentos disponíveis.

### Métricas
- Faithfulness: 0.xx
- Answer Relevancy: 0.xx
```

---

## 7. README e documentação de portfólio

### Estrutura recomendada do README

```text
README.md
├── Nome e resumo do projeto
├── Problema de negócio
├── Solução proposta
├── Arquitetura
├── Stack técnica
├── Como rodar localmente
├── Como ingerir documentos
├── Como fazer perguntas
├── Exemplos de respostas
├── Métricas de avaliação
├── Limitações
├── Roadmap
└── Prints ou demo
```

### Mensagem de posicionamento

```text
O AgroTech é uma plataforma experimental de análise financeira com RAG para consulta de DREs de empresas do agronegócio. O sistema recupera trechos relevantes, gera respostas fundamentadas e exibe fontes e métricas de qualidade.
```

---

## 8. Roadmap do Nível 2 para o Codex

```mermaid
flowchart TD
    A[Validar MVP] --> B[Adicionar taxonomia de documentos]
    B --> C[Ingerir poucos documentos contextuais]
    C --> D[Criar roteador de perguntas]
    D --> E[Melhorar prompt e fontes]
    E --> F[Criar dataset de avaliação]
    F --> G[Implementar métricas básicas]
    G --> H[Melhorar interface]
    H --> I[Atualizar README]
    I --> J[Preparar demo]
```

### 🤖 Tarefas recomendadas para Codex

#### Tarefa 1 — Criar taxonomia documental

- **Objetivo:** diferenciar DREs, documentos econômicos e guias.
- **Arquivos/módulos:** `app/ingestion/document_classifier.py`, `app/db/models.py`, `docs/document_taxonomy.md`.
- **Codex deve fazer:** criar classificação simples e validação de `document_type`.
- **Codex não deve fazer:** baixar documentos automaticamente ou criar taxonomia extensa.
- **Resultado esperado:** documentos com tipo e uso permitido.
- **Critérios de aceite:** `evaluation_only` não aparece no retriever; DREs são `financial_primary`.
- **Testes:** cadastro de documentos por tipo.

#### Tarefa 2 — Implementar roteador de perguntas

- **Objetivo:** classificar perguntas e definir fontes prioritárias.
- **Arquivos/módulos:** `app/rag/question_router.py`, `tests/test_question_router.py`.
- **Codex deve fazer:** criar regras simples para factual, comparativa, interpretativa, recomendativa e fora do escopo.
- **Codex não deve fazer:** usar classificador ML complexo.
- **Resultado esperado:** categoria e estratégia de recuperação por pergunta.
- **Critérios de aceite:** perguntas de investimento são recusadas; factuais priorizam DREs.
- **Testes:** catálogo de perguntas por categoria.

#### Tarefa 3 — Criar avaliação básica

- **Objetivo:** registrar métricas de qualidade por resposta.
- **Arquivos/módulos:** `app/evaluation/`, `data/evaluation/questions_seed.json`, `scripts/run_evaluation.py`.
- **Codex deve fazer:** criar estrutura para métricas básicas e relatório simples.
- **Codex não deve fazer:** implementar todas as métricas avançadas.
- **Resultado esperado:** execução de avaliação em conjunto pequeno de perguntas.
- **Critérios de aceite:** métricas salvas no banco ou exportadas em CSV/Markdown.
- **Testes:** rodar avaliação com 5 perguntas.

#### Tarefa 4 — Melhorar interface de fontes

- **Objetivo:** exibir resposta, fontes, trechos e métricas.
- **Arquivos/módulos:** templates, JS, CSS, rotas de resposta.
- **Codex deve fazer:** ajustar UI para mostrar fontes separadas por tipo.
- **Codex não deve fazer:** redesenhar tudo sem necessidade.
- **Resultado esperado:** usuário vê de onde veio a resposta.
- **Critérios de aceite:** cada resposta exibe documento, empresa, ano e trecho.
- **Testes:** pergunta factual e recomendativa na interface.

---

## 9. Critérios de conclusão do Nível 2

O Nível 2 está concluído quando:

- [ ] O MVP segue funcionando.
- [ ] Documentos contextuais são classificados e recuperados corretamente.
- [ ] DREs continuam prioritárias para fatos financeiros.
- [ ] Recomendações exibem evidência e limitação.
- [ ] Dataset inicial de perguntas existe.
- [ ] Métricas básicas são calculadas ou registradas.
- [ ] Interface mostra fontes, trechos e histórico.
- [ ] README está pronto para portfólio.
- [ ] Há exemplos de perguntas e prints/demo.

## Próximo passo após concluir este relatório

Após concluir o Nível 2, usar o **Relatório 3 — Nível 3 — Versão avançada** para otimizar busca, avaliar modelos, implementar reranking, busca híbrida, avaliação robusta e monitoramento mais completo.

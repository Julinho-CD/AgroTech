# Relatório 3 — AgroTech RAG: Nível 3 — Versão avançada

## Visão geral executiva

Este relatório orienta o **Nível 3 — Versão avançada** do AgroTech. Ele deve ser iniciado somente depois que o projeto já tiver um MVP funcional e uma versão intermediária apresentável como portfólio.

O objetivo deste nível é transformar o projeto em uma solução tecnicamente mais robusta, com avaliação mais profunda, busca híbrida, possível reranking, comparação de modelos, otimização de prompts, monitoramento e documentação analítica dos resultados.

```text
Portfólio intermediário → avaliação robusta → busca híbrida → reranking → comparação de modelos → otimização e monitoramento
```

⚠️ Este nível não é necessário para ter um bom projeto de portfólio inicial. Ele deve ser tratado como evolução para aumentar profundidade técnica.

## Decisão sobre dividir o relatório em três níveis

A versão avançada ficaria perigosa se estivesse misturada ao MVP: ela traz técnicas interessantes, mas que podem atrasar o projeto se implementadas cedo demais. Separar este relatório permite preservar ambição sem comprometer entrega.

| Nível | Papel |
|---|---|
| Nível 1 | Fazer funcionar |
| Nível 2 | Tornar apresentável e avaliável |
| Nível 3 | Otimizar, comparar e robustecer |

📌 **Decisão técnica importante:** o Nível 3 deve ser orientado por experimentos. Cada técnica avançada deve melhorar alguma métrica ou resolver um problema observado.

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

## 1. Objetivo do Nível 3

### Objetivo da seção

Definir o escopo avançado sem transformar o projeto em algo grande demais.

### Entregas esperadas

- [ ] Dataset de avaliação mais robusto.
- [ ] Métricas automáticas e revisão manual estruturada.
- [ ] Comparação entre embeddings.
- [ ] Comparação entre modelos de resposta.
- [ ] Busca híbrida vetorial + textual.
- [ ] Reranking, se trouxer ganho mensurável.
- [ ] Otimização de chunking.
- [ ] Monitoramento de latência, custo e qualidade.
- [ ] Relatório de resultados no README ou em `docs/`.

### Fora do escopo mesmo no Nível 3

| Item | Por que evitar |
|---|---|
| Fine-tuning sem necessidade clara | Alto esforço e pouco ganho se o RAG resolver |
| Consultoria financeira definitiva | O projeto é educacional e exploratório |
| Previsão financeira complexa | Exige outro tipo de modelagem e dados |
| Muitas empresas sem curadoria | Pode reduzir qualidade e rastreabilidade |
| Automação sem revisão humana | Alto risco em domínio financeiro |

---

## 2. Estratégia de modelos para o Nível 3

### Recomendação principal

| Componente | Modelo recomendado | Justificativa |
|---|---|---|
| Embeddings | `BAAI/bge-m3` + possível reranker | Melhor qualidade para recuperação multilíngue e documentos variados |
| Resposta | `qwen3:8b` apenas se rodar bem; senão `qwen3:4b` | `8b` pode melhorar raciocínio, mas pode pesar em hardware |
| Estratégia | Comparar modelos e medir resultados | Decisão deve ser baseada em métricas, não preferência subjetiva |

### Matriz de comparação recomendada

| Experimento | Variável alterada | O que manter fixo | Métricas principais |
|---|---|---|---|
| E5 vs bge-m3 | Modelo de embedding | Chunks, perguntas e LLM | Context Precision, Context Recall |
| qwen3:4b vs qwen3:8b | Modelo de resposta | Retriever e prompt | Faithfulness, Answer Relevancy, latência |
| Com e sem reranker | Reranking | Embedding e LLM | Context Precision, taxa de fonte correta |
| Chunk 800 vs 1200 tokens | Chunking | Modelo e perguntas | Recuperação e resposta factual |
| Busca vetorial vs híbrida | Estratégia de busca | Corpus e perguntas | Context Precision e acurácia de fontes |

⚠️ **Atenção:** comparar modelos sem manter as outras variáveis fixas gera conclusões fracas.

---

## 3. Avaliação robusta

### Objetivo da seção

Criar uma avaliação capaz de sustentar decisões técnicas e mostrar evolução mensurável.

### Fluxo avançado de avaliação

```mermaid
flowchart TD
    A[Dataset de avaliação] --> B[Configuração experimental]
    B --> C[Executar pipeline RAG]
    C --> D[Salvar resposta, fontes e latência]
    D --> E[Métricas de recuperação]
    D --> F[Métricas de geração]
    D --> G[Métricas numéricas]
    E --> H[Relatório comparativo]
    F --> H
    G --> H
    H --> I[Decisão técnica]
    I --> J[Ajustar retriever, prompt ou modelo]
```

### Métricas avançadas

| Métrica | O que mede | Quando usar |
|---|---|---|
| Faithfulness | Aderência às fontes | Todas as respostas |
| Answer Relevancy | Alinhamento à pergunta | Todas as respostas |
| Context Precision | Relevância dos chunks | Avaliação do retriever |
| Context Recall | Cobertura de chunks esperados | Perguntas com fontes anotadas |
| BERTScore | Similaridade semântica com gabarito | Respostas textuais |
| ROUGE-L | Sobreposição textual | Resumos e gabaritos simples |
| BLEURT | Qualidade semântica baseada em modelo | Avaliação complementar |
| Entailment/NLI | Se resposta é suportada pelas fontes | Verificação de fidelidade |
| Self-Consistency | Estabilidade entre múltiplas respostas | Perguntas interpretativas |
| Acurácia numérica | Valores financeiros corretos | Perguntas factuais numéricas |
| Latência | Tempo de resposta | Experiência e deploy |
| Taxa de recusa correta | Limites do sistema | Perguntas fora do escopo |

### Dataset robusto

| Categoria | Quantidade alvo |
|---|---:|
| Factual numérica | 25–40 |
| Comparativa entre anos | 20–30 |
| Comparativa entre empresas | 15–20 |
| Interpretativa | 15–20 |
| Recomendativa | 15–20 |
| Fora do escopo | 15–20 |
| Perguntas adversariais | 10–15 |

📌 **Decisão técnica importante:** perguntas factuais numéricas devem ter gabarito manual confiável. Não usar LLM para inventar gabarito financeiro.

---

## 4. Busca híbrida

### Objetivo da seção

Combinar busca vetorial com busca textual para melhorar recuperação de termos financeiros específicos.

### Por que busca híbrida faz sentido

Em DREs, termos exatos importam: “receita líquida”, “lucro bruto”, “despesas operacionais”, “resultado financeiro”. A busca vetorial pode capturar semântica, mas a busca textual pode recuperar termos contábeis exatos.

### Estratégia conceitual

```text
score_final = 0.65 * score_vetorial + 0.35 * score_textual
```

### Diagrama

```mermaid
flowchart TD
    A[Pergunta] --> B[Embedding da pergunta]
    A --> C[Consulta textual]
    B --> D[Busca vetorial pgvector]
    C --> E[Busca textual PostgreSQL]
    D --> F[Resultados vetoriais]
    E --> G[Resultados textuais]
    F --> H[Combinação de scores]
    G --> H
    H --> I[Top-k final]
    I --> J[Contexto para LLM]
```

### Boas práticas

- Começar com pesos simples.
- Avaliar com perguntas fixas.
- Não descartar filtros estruturados.
- Registrar scores separadamente.
- Documentar ganhos e perdas.

---

## 5. Reranking

### Objetivo da seção

Reordenar os chunks candidatos para aumentar precisão antes de enviar contexto ao LLM.

### Quando usar reranking

✅ Usar quando:

- top-k inicial retorna muitos chunks parcialmente relevantes;
- perguntas comparativas recuperam trechos confusos;
- documentos contextuais competem com DREs;
- context precision está baixo.

❌ Evitar quando:

- o retriever básico ainda está mal configurado;
- filtros de empresa/ano não funcionam;
- não há dataset para medir ganho;
- latência já está alta.

### Fluxo com reranking

```mermaid
flowchart TD
    A[Pergunta] --> B[Retriever top-20]
    B --> C[Chunks candidatos]
    C --> D[Reranker]
    D --> E[Top-5 reordenado]
    E --> F[Prompt com contexto final]
    F --> G[LLM]
```

### Critério de aceite

Reranking só deve permanecer se melhorar pelo menos uma métrica relevante, como:

- Context Precision;
- taxa de fonte correta;
- faithfulness;
- avaliação manual.

---

## 6. Otimização de chunking

### Objetivo da seção

Testar estratégias de chunking para documentos financeiros.

### Estratégias a comparar

| Estratégia | Hipótese | Métrica de decisão |
|---|---|---|
| 800 tokens + overlap 100 | Mais precisão local | Context Precision |
| 1200 tokens + overlap 200 | Mais contexto por chunk | Faithfulness e acurácia factual |
| Por página | Simples e rastreável | Fonte correta |
| Por seção | Melhor semântica financeira | Context Recall |
| Por tabela convertida em Markdown | Melhor perguntas numéricas | Acurácia numérica |

⚠️ **Atenção:** mudar chunking exige regenerar embeddings e versionar o experimento.

---

## 7. Comparação de modelos de resposta

### Objetivo da seção

Comparar qualidade entre modelos sem perder controle experimental.

### Modelos

| Modelo | Uso recomendado | Risco |
|---|---|---|
| `qwen3:4b` | Baseline local estável | Pode ter limitações em respostas complexas |
| `qwen3:8b` | Teste avançado se hardware permitir | Latência e consumo maiores |
| `gemma3:4b` | Alternativa comparativa | Pode variar em estilo e fidelidade |

### Critérios de comparação

- qualidade factual;
- aderência às fontes;
- clareza da resposta;
- cautela nas recomendações;
- latência;
- taxa de respostas sem fonte;
- avaliação manual.

### Tabela de experimento sugerida

| Pergunta | Retriever | Modelo | Faithfulness | Relevancy | Latência | Observação manual |
|---|---|---|---:|---:|---:|---|
| Q001 | bge-m3 + pgvector | qwen3:4b |  |  |  |  |
| Q001 | bge-m3 + pgvector | qwen3:8b |  |  |  |  |

---

## 8. Observabilidade e monitoramento

### Objetivo da seção

Medir comportamento do sistema em uso real ou demo.

### Métricas operacionais

| Métrica | Finalidade |
|---|---|
| Latência total | Experiência do usuário |
| Latência de recuperação | Desempenho do banco/retriever |
| Latência do LLM | Custo computacional |
| Top-k usado | Diagnóstico de recuperação |
| Número de tokens no contexto | Controle de prompt |
| Taxa de erro | Estabilidade |
| Perguntas sem resposta | Cobertura documental |
| Feedback médio | Qualidade percebida |

### Logs mínimos avançados

```json
{
  "question_id": "Q123",
  "retriever": "hybrid_bge_m3",
  "response_model": "qwen3:4b",
  "top_k": 8,
  "latency_ms": 4200,
  "context_tokens": 3100,
  "status": "completed"
}
```

---

## 9. Roadmap do Nível 3 para o Codex

```mermaid
flowchart TD
    A[Congelar baseline do Nível 2] --> B[Expandir dataset de avaliação]
    B --> C[Rodar avaliação baseline]
    C --> D[Testar bge-m3]
    D --> E[Testar busca híbrida]
    E --> F[Testar reranking]
    F --> G[Testar qwen3:8b se viável]
    G --> H[Comparar resultados]
    H --> I[Escolher configuração final]
    I --> J[Documentar experimentos]
```

### 🤖 Tarefas recomendadas para Codex

#### Tarefa 1 — Criar framework de experimentos

- **Objetivo:** rodar configurações diferentes de RAG de forma comparável.
- **Arquivos/módulos:** `app/evaluation/experiment_runner.py`, `configs/experiments/`, `scripts/run_experiment.py`.
- **Codex deve fazer:** permitir configurar embedding, modelo, top-k, chunking e estratégia de busca.
- **Codex não deve fazer:** mudar várias coisas sem registrar configuração.
- **Resultado esperado:** resultados comparáveis por experimento.
- **Critérios de aceite:** cada execução salva configuração, métricas e outputs.
- **Testes:** rodar experimento pequeno com 3 perguntas.

#### Tarefa 2 — Implementar busca híbrida

- **Objetivo:** combinar busca vetorial e textual.
- **Arquivos/módulos:** `app/rag/hybrid_retriever.py`, `tests/test_hybrid_retriever.py`.
- **Codex deve fazer:** retornar scores vetoriais, textuais e final.
- **Codex não deve fazer:** remover filtros estruturados.
- **Resultado esperado:** top-k combinado e rastreável.
- **Critérios de aceite:** resultados respeitam empresa/ano/tipo.
- **Testes:** perguntas com termos financeiros exatos.

#### Tarefa 3 — Implementar reranking opcional

- **Objetivo:** reordenar chunks candidatos.
- **Arquivos/módulos:** `app/rag/reranker.py`, `configs/rag.yaml`, `tests/test_reranker.py`.
- **Codex deve fazer:** tornar reranking configurável.
- **Codex não deve fazer:** tornar reranking obrigatório se for lento.
- **Resultado esperado:** melhoria mensurável ou decisão de não usar.
- **Critérios de aceite:** comparação com e sem reranking documentada.
- **Testes:** medir context precision em amostra fixa.

#### Tarefa 4 — Comparar modelos de resposta

- **Objetivo:** avaliar `qwen3:4b`, `gemma3:4b` e `qwen3:8b` se viável.
- **Arquivos/módulos:** `scripts/compare_response_models.py`, `docs/model_comparison.md`.
- **Codex deve fazer:** usar mesmas perguntas, fontes e prompt.
- **Codex não deve fazer:** alterar prompt entre modelos sem registrar.
- **Resultado esperado:** tabela comparativa com qualidade e latência.
- **Critérios de aceite:** decisão final justificada por métricas.
- **Testes:** amostra de 10 perguntas.

#### Tarefa 5 — Gerar relatório técnico de avaliação

- **Objetivo:** documentar ganhos, limites e configuração final.
- **Arquivos/módulos:** `docs/evaluation_report.md`, README.
- **Codex deve fazer:** resumir experimentos, métricas e decisão final.
- **Codex não deve fazer:** inflar resultados ou ocultar limitações.
- **Resultado esperado:** relatório claro para portfólio.
- **Critérios de aceite:** contém metodologia, resultados, limitações e próximos passos.
- **Testes:** revisão manual do relatório.

---

## 10. Critérios de conclusão do Nível 3

O Nível 3 está concluído quando:

- [ ] Existe baseline congelado do Nível 2.
- [ ] Dataset de avaliação foi expandido.
- [ ] Experimentos são reproduzíveis.
- [ ] Há comparação entre embeddings ou justificativa para não trocar.
- [ ] Busca híbrida foi testada.
- [ ] Reranking foi testado ou descartado com justificativa.
- [ ] Modelos de resposta foram comparados de forma controlada.
- [ ] Métricas avançadas são apresentadas com interpretação.
- [ ] README ou `docs/evaluation_report.md` documenta resultados.
- [ ] A configuração final é justificada por qualidade, latência e simplicidade.

## Resultado esperado do projeto após os três níveis

Ao final dos três níveis, o AgroTech deve ser apresentável como um projeto completo de portfólio que demonstra:

- engenharia de dados com PDFs financeiros;
- PostgreSQL + pgvector;
- RAG com metadados e fontes;
- LLMs locais ou leves;
- avaliação de recuperação e geração;
- preocupação com segurança, limites e confiabilidade;
- produto web demonstrável;
- evolução incremental bem documentada.

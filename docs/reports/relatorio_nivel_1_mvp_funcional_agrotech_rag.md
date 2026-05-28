# Relatório 1 — AgroTech RAG: Nível 1 — MVP funcional

## Visão geral executiva

Este relatório orienta a construção do **Nível 1 — MVP funcional** do AgroTech, um assistente financeiro com RAG para consulta de DREs de empresas do agronegócio. O objetivo deste nível é fazer o fluxo central funcionar de ponta a ponta, com foco em **DREs**, **PostgreSQL**, **pgvector**, **ingestão de PDFs**, **embeddings**, **recuperação de contexto**, **resposta com fontes** e **validação básica**.

Neste nível, o projeto não deve tentar resolver tudo. A prioridade é provar que a arquitetura mínima funciona:

```text
PDFs de DREs → extração → chunks → embeddings → PostgreSQL + pgvector → pergunta → recuperação → resposta com fontes
```

O MVP deve ser simples, estável e fácil de testar. Ele deve evitar documentos econômicos externos, métricas avançadas, reranking, autenticação, dashboards sofisticados e múltiplos modelos em produção.

## Decisão sobre dividir o relatório em três níveis

Separar o relatório único em três relatórios é uma decisão melhor para este projeto. O relatório original ficou completo, mas misturava decisões de MVP, versão intermediária e versão avançada. Isso pode induzir o Codex a tentar implementar coisas demais de uma vez.

| Motivo | Benefício da separação |
|---|---|
| Escopo mais claro | Cada documento orienta apenas uma fase do projeto |
| Menos risco de overengineering | O MVP não carrega métricas e recursos avançados antes da hora |
| Melhor uso do Codex | Prompts ficam mais objetivos e verificáveis |
| Melhor portfólio | Cada versão pode ser apresentada como evolução técnica real |
| Melhor controle de qualidade | Cada nível tem critérios de aceite próprios |

📌 **Decisão técnica importante:** o Nível 1 deve ser tratado como fundação. Ele não precisa impressionar pela quantidade de recursos, mas pela clareza, funcionamento e rastreabilidade.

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

## 1. Objetivo do Nível 1

### Objetivo da seção

Definir exatamente o que o MVP deve entregar e o que deve ficar fora do escopo.

### Explicação técnica

O MVP é a primeira versão funcional do AgroTech. Ele deve responder perguntas sobre DREs usando RAG local/controlado, com persistência em PostgreSQL e busca vetorial com pgvector. A principal entrega é demonstrar que os documentos financeiros conseguem ser ingeridos, vetorizados, recuperados e usados para gerar respostas fundamentadas.

### Aplicação no projeto

O MVP deve usar prioritariamente os PDFs de DREs já disponíveis para BrasilAgro e Pomifrutas. Pela auditoria anterior, foram identificados arquivos de 2020, 2021 e 2022. A existência de 2023 deve ser validada antes de prometer análise 2020–2023.

### Checklist do MVP

- [ ] O projeto roda localmente.
- [ ] Existe `.env.example` sem segredos.
- [ ] PostgreSQL sobe localmente ou via Docker.
- [ ] pgvector está habilitado.
- [ ] DREs são cadastradas com empresa, ano, tipo e caminho.
- [ ] PDFs são extraídos página a página.
- [ ] Chunks são gerados com metadados.
- [ ] Embeddings são salvos no banco.
- [ ] Busca vetorial retorna chunks relevantes.
- [ ] Perguntas são respondidas com fontes.
- [ ] Interações são registradas.
- [ ] README explica como rodar e testar.

### Fora do escopo no Nível 1

| Item | Motivo para adiar |
|---|---|
| Documentos econômicos e guias externos | Aumentam ruído antes de validar DREs |
| Reranking | Só faz sentido após busca vetorial básica funcionar |
| Métricas avançadas | Exigem dataset de avaliação estruturado |
| Upload público de documentos | Aumenta complexidade de segurança e validação |
| Autenticação | Não é necessária para demo local de portfólio |
| Dashboard financeiro | Pode desviar foco do RAG |
| Comparação extensa de modelos | O MVP deve ter modelo padrão estável |

---

## 2. Estratégia de modelos para o Nível 1

### Objetivo da seção

Definir modelos leves para embeddings e resposta, priorizando estabilidade, custo computacional baixo e facilidade de depuração.

### Recomendação principal

| Componente | Modelo recomendado | Justificativa |
|---|---|---|
| Embeddings | `intfloat/multilingual-e5-small` | Leve, multilíngue, suficiente para MVP em português e fácil de testar |
| Resposta | `qwen3:4b` ou `llama3.2:3b` | Modelos locais leves para gerar respostas curtas e fundamentadas |
| Estratégia | Leve, estável e fácil de testar | Evita travar o projeto por hardware ou latência |

### Como usar o embedding `multilingual-e5-small`

Este modelo é adequado para gerar embeddings de perguntas e chunks em português. No MVP, ele deve ser usado de forma consistente: o mesmo modelo deve vetorizar documentos e perguntas.

⚠️ **Atenção:** a dimensão do embedding precisa ser confirmada na implementação e refletida na tabela `chunk_embeddings`. Não hardcodar dimensão sem validar.

### Como usar `qwen3:4b` ou `llama3.2:3b`

A camada de geração deve receber apenas a pergunta e os chunks recuperados. O modelo não deve receber todos os documentos nem ser usado para fazer busca.

Prompt mínimo recomendado:

```text
Você é um assistente financeiro para análise de DREs.
Responda apenas com base nos trechos fornecidos.
Se os trechos não forem suficientes, informe claramente a limitação.
Não invente números, anos, empresas ou causas.
Sempre cite as fontes usadas com empresa, ano, documento, página e seção quando disponíveis.
```

### Decisões recomendadas

| Decisão | Recomendação | Justificativa | Risco se ignorar |
|---|---|---|---|
| Começar com modelo leve | ✅ Sim | Reduz barreira de execução local | Projeto pode ficar lento ou inviável |
| Usar um único embedding no MVP | ✅ Sim | Facilita depuração e consistência | Comparações prematuras confundem |
| Comparar muitos LLMs no MVP | ❌ Evitar | Aumenta escopo sem necessidade | MVP não fica pronto |
| Registrar modelo usado | ✅ Sim | Permite rastreabilidade | Difícil comparar versões depois |

---

## 3. Arquitetura mínima do MVP

### Objetivo da seção

Definir a arquitetura mínima necessária para o MVP funcionar sem excesso de camadas.

### Diagrama da arquitetura MVP

```mermaid
flowchart TD
    A[Usuário] --> B[Site/Chat]
    B --> C[Backend Python]
    C --> D[Retriever RAG]
    D --> E[(PostgreSQL + pgvector)]
    C --> F[LLM local]
    F --> G[Resposta]
    G --> B
    C --> H[Logs e histórico]
    H --> E
    I[Scripts de ingestão] --> E
    J[PDFs de DREs] --> I
```

### Camadas mínimas

| Camada | Responsabilidade | Benefício | Risco se mal implementada |
|---|---|---|---|
| Frontend/site | Enviar pergunta e mostrar resposta/fontes | Demo visual | Interface sem fontes reduz confiança |
| Backend/API | Orquestrar pergunta, recuperação e resposta | Centraliza fluxo | Arquivo único acoplado |
| Ingestão | Extrair PDFs e criar chunks | Base do RAG | Chunks ruins geram respostas ruins |
| Banco | Persistir documentos, chunks e interações | Rastreabilidade | Dados sem metadados |
| pgvector | Buscar chunks por similaridade | Recuperação semântica | Resultado errado sem filtros |
| Geração | Criar resposta com base nos chunks | Experiência final | Alucinação se prompt for frouxo |

### Estrutura de pastas recomendada para o MVP

```text
project-root/
├── app/
│   ├── api/
│   │   ├── routes_health.py
│   │   ├── routes_documents.py
│   │   └── routes_rag.py
│   ├── core/
│   │   ├── config.py
│   │   └── logging.py
│   ├── db/
│   │   ├── connection.py
│   │   ├── schema.sql
│   │   └── repositories.py
│   ├── ingestion/
│   │   ├── pdf_loader.py
│   │   ├── text_cleaner.py
│   │   ├── chunker.py
│   │   └── ingestion_service.py
│   └── rag/
│       ├── embeddings.py
│       ├── retriever.py
│       ├── prompt_builder.py
│       └── answer_generator.py
├── frontend/
│   ├── templates/
│   └── static/
├── data/
│   └── raw/dres/
├── scripts/
│   ├── init_db.py
│   ├── ingest_dres.py
│   └── test_vector_search.py
├── tests/
├── docker-compose.yml
├── .env.example
├── README.md
└── relatorio_nivel_1_mvp_funcional_agrotech_rag.md
```

---

## 4. Modelagem mínima do banco

### Objetivo da seção

Criar somente as tabelas necessárias para o RAG funcionar com rastreabilidade.

### Tabelas mínimas

| Tabela | Finalidade |
|---|---|
| `companies` | Empresas analisadas |
| `documents` | PDFs ingeridos |
| `document_chunks` | Trechos dos documentos |
| `chunk_embeddings` | Vetores dos chunks |
| `questions` | Perguntas feitas |
| `answers` | Respostas geradas |
| `answer_sources` | Chunks usados em cada resposta |

### SQL conceitual

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE companies (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    sector VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE documents (
    id SERIAL PRIMARY KEY,
    company_id INTEGER REFERENCES companies(id),
    title VARCHAR(500) NOT NULL,
    document_type VARCHAR(100) NOT NULL,
    year INTEGER,
    source VARCHAR(500),
    file_path TEXT,
    file_hash VARCHAR(128),
    ingestion_status VARCHAR(50) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE document_chunks (
    id SERIAL PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    page_number INTEGER,
    section VARCHAR(255),
    token_count INTEGER,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(document_id, chunk_index)
);

CREATE TABLE chunk_embeddings (
    id SERIAL PRIMARY KEY,
    chunk_id INTEGER NOT NULL REFERENCES document_chunks(id) ON DELETE CASCADE,
    embedding VECTOR, -- ajustar dimensão após validar o modelo
    embedding_model VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

📌 **Decisão técnica importante:** no MVP, é aceitável começar com `VECTOR` sem dimensão explícita se a stack permitir, ou ajustar a dimensão após validar o modelo. O importante é documentar a decisão.

---

## 5. Ingestão de DREs no MVP

### Fluxo de ingestão

```mermaid
flowchart TD
    A[PDF da DRE] --> B[Extrair texto por página]
    B --> C[Normalizar texto]
    C --> D[Associar metadados manuais]
    D --> E[Criar chunks]
    E --> F[Gerar embeddings]
    F --> G[Salvar chunks e embeddings]
    G --> H[Testar busca vetorial]
```

### Pseudoetapas

1. Ler PDF.
2. Extrair texto por página.
3. Normalizar quebras e espaços.
4. Associar empresa, ano, tipo `dre`, página e fonte.
5. Criar chunks de 800 a 1.200 tokens com overlap de 100 a 200 tokens.
6. Gerar embedding com `intfloat/multilingual-e5-small`.
7. Salvar no PostgreSQL + pgvector.
8. Validar com pergunta simples.

### Validação mínima

- [ ] O PDF gera texto não vazio.
- [ ] Cada chunk tem empresa, ano e página.
- [ ] Embeddings são gerados para todos os chunks.
- [ ] Uma busca por “receita líquida BrasilAgro 2022” retorna chunks da BrasilAgro.
- [ ] Uma pergunta sobre ano inexistente retorna limitação.

---

## 6. RAG mínimo

### Fluxo de pergunta

```mermaid
sequenceDiagram
    actor U as Usuário
    participant FE as Frontend
    participant API as Backend
    participant RET as Retriever
    participant DB as PostgreSQL/pgvector
    participant LLM as qwen3:4b ou llama3.2:3b

    U->>FE: Envia pergunta
    FE->>API: POST /ask
    API->>RET: Gera embedding e busca chunks
    RET->>DB: Consulta vetorial com filtros
    DB-->>RET: Retorna chunks e fontes
    API->>LLM: Envia pergunta + contexto
    LLM-->>API: Resposta fundamentada
    API->>DB: Salva pergunta, resposta e fontes
    API-->>FE: Retorna resposta e fontes
```

### Regras de resposta

- Responder apenas com base nos chunks.
- Informar quando o contexto for insuficiente.
- Não inventar números financeiros.
- Não criar recomendações definitivas.
- Citar documentos, empresa, ano, página e seção quando disponíveis.

### Endpoint mínimo

```json
POST /ask
{
  "question": "Qual foi a receita líquida da BrasilAgro em 2022?",
  "company": "BrasilAgro",
  "year": 2022,
  "document_types": ["dre"]
}
```

---

## 7. Validação e testes do MVP

### Testes manuais essenciais

| Teste | Resultado esperado |
|---|---|
| Pergunta sobre empresa existente | Retorna resposta com fonte da empresa correta |
| Pergunta sobre ano existente | Retorna chunks do ano correto |
| Pergunta sobre ano ausente | Informa limitação |
| Pergunta fora do escopo | Recusa ou limita |
| Busca vetorial sem LLM | Retorna top-k chunks com similaridade |

### Testes automatizados iniciais

- `test_text_cleaner.py`
- `test_chunker.py`
- `test_db_connection.py`
- `test_retriever_filters.py`
- `test_prompt_builder.py`

---

## 8. Roadmap do Nível 1 para o Codex

```mermaid
flowchart TD
    A[Auditoria do repositório atual] --> B[Limpeza de domínio antigo]
    B --> C[Configuração .env e dependências]
    C --> D[PostgreSQL + pgvector]
    D --> E[Modelagem mínima]
    E --> F[Pipeline de ingestão]
    F --> G[Embeddings e persistência]
    G --> H[Retriever com filtros]
    H --> I[Prompt e geração]
    I --> J[Frontend com resposta e fontes]
    J --> K[Testes e README]
```

### 🤖 Tarefas recomendadas para Codex

#### Tarefa 1 — Auditoria inicial

- **Objetivo:** mapear o estado atual sem alterar arquivos.
- **Arquivos/módulos:** `SITE/`, `DREs/`, dependências, templates, rotas, scripts antigos.
- **Codex deve fazer:** listar estrutura, identificar domínio antigo, credenciais, rotas quebradas e dependências.
- **Codex não deve fazer:** alterar, apagar, mover ou instalar nada.
- **Resultado esperado:** diagnóstico com componentes a reaproveitar, refatorar e reconstruir.
- **Critérios de aceite:** nenhum arquivo modificado; riscos documentados.
- **Testes:** conferência manual da árvore e dos arquivos citados.

#### Tarefa 2 — Criar camada de banco

- **Objetivo:** configurar PostgreSQL + pgvector para MVP.
- **Arquivos/módulos:** `app/db/`, `scripts/init_db.py`, `.env.example`, `docker-compose.yml`.
- **Codex deve fazer:** criar conexão, schema mínimo, habilitar pgvector e testes básicos.
- **Codex não deve fazer:** inserir dados fictícios complexos ou hardcodar credenciais.
- **Resultado esperado:** banco inicial funcional.
- **Critérios de aceite:** tabelas criadas; extensão habilitada; conexão via `.env`.
- **Testes:** conexão, criação de tabelas, inserção de empresa/documento/chunk.

#### Tarefa 3 — Criar ingestão de DREs

- **Objetivo:** transformar PDFs em chunks com metadados.
- **Arquivos/módulos:** `app/ingestion/`, `scripts/ingest_dres.py`, `tests/test_ingestion.py`.
- **Codex deve fazer:** extrair texto, limpar, chunkar, preservar página e metadados.
- **Codex não deve fazer:** extrair tabelas perfeitas ou ingerir tudo sem validação.
- **Resultado esperado:** chunks persistidos para um PDF.
- **Critérios de aceite:** texto não vazio; chunks com empresa/ano/página; status de ingestão.
- **Testes:** ingestão de um PDF e consulta dos chunks.

#### Tarefa 4 — Criar retriever e resposta mínima

- **Objetivo:** responder perguntas com chunks recuperados.
- **Arquivos/módulos:** `app/rag/`, `app/api/routes_rag.py`, `tests/test_retriever.py`.
- **Codex deve fazer:** gerar embedding da pergunta, buscar top-k, montar prompt, chamar LLM local.
- **Codex não deve fazer:** implementar métricas avançadas ou reranking.
- **Resultado esperado:** resposta com fontes.
- **Critérios de aceite:** pergunta sobre documento existente retorna fonte correta.
- **Testes:** perguntas factuais e perguntas sem contexto.

---

## 9. Critérios de conclusão do Nível 1

O Nível 1 está concluído quando:

- [ ] A aplicação roda localmente.
- [ ] O banco PostgreSQL + pgvector funciona.
- [ ] Pelo menos um PDF de cada empresa foi ingerido.
- [ ] O retriever retorna chunks relevantes com metadados.
- [ ] O LLM responde usando apenas contexto recuperado.
- [ ] A interface mostra resposta e fontes.
- [ ] O README permite reproduzir o MVP.
- [ ] Há testes mínimos para ingestão, banco e recuperação.

## Próximo passo após concluir este relatório

Após concluir o Nível 1, usar o **Relatório 2 — Nível 2 — Portfólio intermediário** para adicionar documentos contextuais, métricas básicas, histórico melhorado, interface mais polida e documentação de portfólio.

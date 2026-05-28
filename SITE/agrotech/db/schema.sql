CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS companies (
    id BIGSERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    sector TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS documents (
    id BIGSERIAL PRIMARY KEY,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    title TEXT NOT NULL,
    document_type TEXT NOT NULL,
    year INTEGER,
    source TEXT,
    file_path TEXT,
    file_hash TEXT,
    source_scope TEXT,
    allowed_usage TEXT,
    is_financial_fact_source BOOLEAN,
    accounting_priority TEXT,
    cpc_number TEXT,
    cpc_title TEXT,
    topic TEXT,
    version TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    ingestion_status TEXT NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE documents
ADD COLUMN IF NOT EXISTS source_scope TEXT;

ALTER TABLE documents
ADD COLUMN IF NOT EXISTS allowed_usage TEXT;

ALTER TABLE documents
ADD COLUMN IF NOT EXISTS is_financial_fact_source BOOLEAN;

ALTER TABLE documents
ADD COLUMN IF NOT EXISTS accounting_priority TEXT;

ALTER TABLE documents
ADD COLUMN IF NOT EXISTS cpc_number TEXT;

ALTER TABLE documents
ADD COLUMN IF NOT EXISTS cpc_title TEXT;

ALTER TABLE documents
ADD COLUMN IF NOT EXISTS topic TEXT;

ALTER TABLE documents
ADD COLUMN IF NOT EXISTS version TEXT;

ALTER TABLE documents
ADD COLUMN IF NOT EXISTS metadata JSONB NOT NULL DEFAULT '{}'::jsonb;

CREATE UNIQUE INDEX IF NOT EXISTS documents_file_hash_unique
ON documents (file_hash)
WHERE file_hash IS NOT NULL;

CREATE TABLE IF NOT EXISTS document_chunks (
    id BIGSERIAL PRIMARY KEY,
    document_id BIGINT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    page_number INTEGER,
    section TEXT,
    token_count INTEGER,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    search_vector tsvector GENERATED ALWAYS AS (to_tsvector('portuguese', chunk_text)) STORED,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(document_id, chunk_index)
);

CREATE TABLE IF NOT EXISTS chunk_embeddings (
    id BIGSERIAL PRIMARY KEY,
    chunk_id BIGINT NOT NULL REFERENCES document_chunks(id) ON DELETE CASCADE,
    document_id BIGINT REFERENCES documents(id) ON DELETE CASCADE,
    embedding vector NOT NULL,
    embedding_model TEXT NOT NULL,
    embedding_dimension INTEGER,
    embedding_version TEXT NOT NULL DEFAULT 'v1',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(chunk_id, embedding_model, embedding_version)
);

ALTER TABLE document_chunks
ADD COLUMN IF NOT EXISTS search_vector tsvector
GENERATED ALWAYS AS (to_tsvector('portuguese', chunk_text)) STORED;

DROP INDEX IF EXISTS chunk_embeddings_embedding_idx;

ALTER TABLE chunk_embeddings
ALTER COLUMN embedding TYPE vector;

ALTER TABLE chunk_embeddings
ADD COLUMN IF NOT EXISTS document_id BIGINT REFERENCES documents(id) ON DELETE CASCADE;

ALTER TABLE chunk_embeddings
ADD COLUMN IF NOT EXISTS embedding_dimension INTEGER;

ALTER TABLE chunk_embeddings
ADD COLUMN IF NOT EXISTS embedding_version TEXT NOT NULL DEFAULT 'v1';

ALTER TABLE chunk_embeddings
DROP CONSTRAINT IF EXISTS chunk_embeddings_chunk_id_embedding_model_key;

CREATE UNIQUE INDEX IF NOT EXISTS chunk_embeddings_chunk_model_version_unique
ON chunk_embeddings (chunk_id, embedding_model, embedding_version);

UPDATE chunk_embeddings ce
SET document_id = dc.document_id
FROM document_chunks dc
WHERE ce.chunk_id = dc.id AND ce.document_id IS NULL;

UPDATE chunk_embeddings
SET embedding_dimension = vector_dims(embedding)
WHERE embedding_dimension IS NULL;

CREATE INDEX IF NOT EXISTS document_chunks_search_vector_idx
ON document_chunks USING GIN (search_vector);

CREATE INDEX IF NOT EXISTS chunk_embeddings_model_version_idx
ON chunk_embeddings (embedding_model, embedding_version, embedding_dimension);

CREATE TABLE IF NOT EXISTS dre_lines (
    id BIGSERIAL PRIMARY KEY,
    document_id BIGINT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    company_id BIGINT NOT NULL REFERENCES companies(id),
    account_code TEXT NOT NULL,
    account_description TEXT NOT NULL,
    normalized_account TEXT,
    period_year INTEGER NOT NULL,
    period_label TEXT,
    amount NUMERIC,
    unit TEXT,
    basis TEXT,
    page_number INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(document_id, account_code, period_year, basis)
);

CREATE INDEX IF NOT EXISTS dre_lines_company_year_idx
ON dre_lines (company_id, period_year);

CREATE INDEX IF NOT EXISTS dre_lines_normalized_account_idx
ON dre_lines (normalized_account);

CREATE TABLE IF NOT EXISTS questions (
    id BIGSERIAL PRIMARY KEY,
    user_key TEXT NOT NULL DEFAULT 'agrotech',
    question TEXT NOT NULL,
    filters JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS answers (
    id BIGSERIAL PRIMARY KEY,
    question_id BIGINT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    answer TEXT NOT NULL,
    metrics JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS answer_sources (
    id BIGSERIAL PRIMARY KEY,
    answer_id BIGINT NOT NULL REFERENCES answers(id) ON DELETE CASCADE,
    chunk_id BIGINT NOT NULL REFERENCES document_chunks(id),
    score DOUBLE PRECISION,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS answer_feedback (
    id BIGSERIAL PRIMARY KEY,
    answer_id BIGINT REFERENCES answers(id) ON DELETE CASCADE,
    user_key TEXT NOT NULL DEFAULT 'agrotech',
    rating TEXT NOT NULL CHECK (rating IN ('up', 'down')),
    comment TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

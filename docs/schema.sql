-- ============================================================
-- RAG Starter Kit — Database Schema (Supabase/PostgreSQL)
-- ============================================================
-- Apply this schema to your Supabase project.
-- CUSTOMIZATION: Modify the "entities" and "entity_documents"
-- tables to match your domain's data model.
-- ============================================================

-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ─── Users ──────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'user',  -- admin, manager, user
    is_active BOOLEAN DEFAULT TRUE,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ,
    last_login TIMESTAMPTZ
);

CREATE INDEX idx_users_email ON users(email);

-- ─── Documents ──────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    document_type VARCHAR(50) NOT NULL DEFAULT 'other',  -- CUSTOMIZATION: your doc types
    description TEXT,
    tags TEXT[] DEFAULT '{}',
    user_id UUID NOT NULL REFERENCES users(id),
    file_path TEXT NOT NULL,
    file_size BIGINT NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'pending',  -- pending, processing, indexed, failed
    metadata JSONB DEFAULT '{}',
    chunk_count INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ,
    indexed_at TIMESTAMPTZ
);

CREATE INDEX idx_documents_user ON documents(user_id);
CREATE INDEX idx_documents_status ON documents(status);
CREATE INDEX idx_documents_type ON documents(document_type);

-- ─── Chats ──────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS chats (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id),
    title VARCHAR(255),
    document_ids UUID[] DEFAULT '{}',
    message_count INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ
);

CREATE INDEX idx_chats_user ON chats(user_id);

-- ─── Messages ───────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    chat_id UUID NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL,  -- user, assistant, system
    content TEXT NOT NULL,
    sources JSONB DEFAULT '[]',
    query_result JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_messages_chat ON messages(chat_id);

-- ─── Domain Entities (CUSTOMIZATION POINT) ──────────────────
-- Rename this table and columns for your domain.
-- Examples: service_reports, patient_records, cases, etc.

CREATE TABLE IF NOT EXISTS entities (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    entity_number VARCHAR(100),
    entity_type VARCHAR(50) NOT NULL DEFAULT 'general',
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    owner_name VARCHAR(255),
    description TEXT,
    owner_id UUID REFERENCES users(id),
    date_opened DATE,
    date_closed DATE,
    deadline DATE,
    last_activity_date DATE,
    notes TEXT,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ
);

CREATE INDEX idx_entities_status ON entities(status);
CREATE INDEX idx_entities_type ON entities(entity_type);
CREATE INDEX idx_entities_number ON entities(entity_number);

-- ─── Entity-Document Links ──────────────────────────────────

CREATE TABLE IF NOT EXISTS entity_documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    entity_id UUID NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    document_role VARCHAR(50) DEFAULT 'other',
    extracted_data JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_entity_docs_entity ON entity_documents(entity_id);
CREATE INDEX idx_entity_docs_document ON entity_documents(document_id);

-- ─── Routines (Automated Queries) ───────────────────────────

CREATE TABLE IF NOT EXISTS routines (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id),
    name VARCHAR(255) NOT NULL,
    query TEXT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    schedule_type VARCHAR(50) NOT NULL DEFAULT 'daily',
    schedule_config JSONB DEFAULT '{}',
    notify_on_results BOOLEAN DEFAULT TRUE,
    last_run_at TIMESTAMPTZ,
    next_run_at TIMESTAMPTZ,
    run_count INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ
);

CREATE INDEX idx_routines_user ON routines(user_id);
CREATE INDEX idx_routines_active ON routines(is_active);

-- ─── Routine Executions ─────────────────────────────────────

CREATE TABLE IF NOT EXISTS routine_executions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    routine_id UUID NOT NULL REFERENCES routines(id) ON DELETE CASCADE,
    status VARCHAR(50) NOT NULL DEFAULT 'success',
    result JSONB DEFAULT '{}',
    error_message TEXT,
    executed_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_routine_exec_routine ON routine_executions(routine_id);

-- ─── Saved Prompts ──────────────────────────────────────────

CREATE TABLE IF NOT EXISTS saved_prompts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id),
    name VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    category VARCHAR(50) DEFAULT 'general',
    variables TEXT[] DEFAULT '{}',
    is_shared BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ
);

CREATE INDEX idx_prompts_user ON saved_prompts(user_id);

-- ─── Read-Only Query Function (for text-to-SQL) ─────────────
-- This function allows the API to execute dynamically generated
-- SELECT queries safely. It prevents mutations.

CREATE OR REPLACE FUNCTION execute_readonly_query(query_text TEXT)
RETURNS JSONB
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
    result JSONB;
BEGIN
    -- Verify it's a SELECT query
    IF NOT (UPPER(TRIM(query_text)) LIKE 'SELECT%') THEN
        RAISE EXCEPTION 'Only SELECT queries are allowed';
    END IF;

    -- Block dangerous keywords
    IF UPPER(query_text) ~ '(INSERT|UPDATE|DELETE|DROP|TRUNCATE|ALTER|CREATE|GRANT|REVOKE)' THEN
        RAISE EXCEPTION 'Query contains forbidden keywords';
    END IF;

    EXECUTE 'SELECT json_agg(row_to_json(t)) FROM (' || query_text || ') t' INTO result;
    RETURN COALESCE(result, '[]'::JSONB);
END;
$$;

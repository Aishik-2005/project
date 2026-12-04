-- CivicPredict Supabase Managed PostgreSQL Schema
-- Idempotent migration preserving all 15 existing SQLAlchemy/Alembic tables,
-- adding pgvector support for RAG chunks and auth_user_id for Supabase Auth linking.

CREATE EXTENSION IF NOT EXISTS vector;

-- 1. Departments
CREATE TABLE IF NOT EXISTS public.departments (
    id SERIAL PRIMARY KEY,
    code VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL UNIQUE,
    description TEXT,
    contact_email VARCHAR(120),
    contact_phone VARCHAR(30),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Wards
CREATE TABLE IF NOT EXISTS public.wards (
    id SERIAL PRIMARY KEY,
    ward_number VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    zone VARCHAR(50) NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    boundary_geojson TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Users (preserves legacy password login + optional Supabase Auth UUID link)
CREATE TABLE IF NOT EXISTS public.users (
    id SERIAL PRIMARY KEY,
    auth_user_id UUID UNIQUE REFERENCES auth.users(id) ON DELETE SET NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    phone_number VARCHAR(20) UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    designation VARCHAR(120) NOT NULL DEFAULT 'Municipal Officer',
    role VARCHAR(50) NOT NULL DEFAULT 'department_officer',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_superuser BOOLEAN NOT NULL DEFAULT FALSE,
    department_id INTEGER REFERENCES public.departments(id) ON DELETE SET NULL,
    ward_id INTEGER REFERENCES public.wards(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.users ADD COLUMN IF NOT EXISTS auth_user_id UUID UNIQUE REFERENCES auth.users(id) ON DELETE SET NULL;
ALTER TABLE public.users ADD COLUMN IF NOT EXISTS phone_number VARCHAR(20);

-- 4. Grievances
CREATE TABLE IF NOT EXISTS public.grievances (
    id SERIAL PRIMARY KEY,
    complaint_number VARCHAR(40) NOT NULL UNIQUE,
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    category VARCHAR(100) NOT NULL,
    department_id INTEGER NOT NULL REFERENCES public.departments(id) ON DELETE RESTRICT,
    ward_id INTEGER NOT NULL REFERENCES public.wards(id) ON DELETE RESTRICT,
    location_label VARCHAR(200) NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    official_status VARCHAR(50) NOT NULL DEFAULT 'Pending',
    priority VARCHAR(50) NOT NULL DEFAULT 'Medium',
    risk_tier VARCHAR(20) NOT NULL DEFAULT 'Low',
    breach_probability DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    confidence_pct DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    dynamic_priority_score DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    sla_window_hours INTEGER NOT NULL DEFAULT 24,
    submitted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    assigned_at TIMESTAMPTZ,
    sla_deadline TIMESTAMPTZ NOT NULL,
    resolved_at TIMESTAMPTZ,
    recommended_action TEXT,
    breach_locked BOOLEAN NOT NULL DEFAULT FALSE,
    supervisor_unlocked BOOLEAN NOT NULL DEFAULT FALSE,
    citizen_confirmed_resolved BOOLEAN,
    citizen_feedback_note TEXT,
    is_simulated BOOLEAN NOT NULL DEFAULT FALSE,
    simulation_run_id VARCHAR(64),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_grievances_dept_status ON public.grievances (department_id, official_status);
CREATE INDEX IF NOT EXISTS ix_grievances_ward_status ON public.grievances (ward_id, official_status);
CREATE INDEX IF NOT EXISTS ix_grievances_risk_deadline ON public.grievances (breach_probability, sla_deadline);
CREATE INDEX IF NOT EXISTS ix_grievances_is_simulated ON public.grievances (is_simulated);

-- 5. Grievance Assignments
CREATE TABLE IF NOT EXISTS public.grievance_assignments (
    id SERIAL PRIMARY KEY,
    grievance_id INTEGER NOT NULL REFERENCES public.grievances(id) ON DELETE CASCADE,
    officer_id INTEGER NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    note TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- 6. Grievance Timeline
CREATE TABLE IF NOT EXISTS public.grievance_timeline (
    id SERIAL PRIMARY KEY,
    grievance_id INTEGER NOT NULL REFERENCES public.grievances(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    detail TEXT NOT NULL,
    actor VARCHAR(120) NOT NULL DEFAULT 'System',
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. Escalation History
CREATE TABLE IF NOT EXISTS public.escalation_history (
    id SERIAL PRIMARY KEY,
    alert_code VARCHAR(40) NOT NULL UNIQUE,
    grievance_id INTEGER NOT NULL REFERENCES public.grievances(id) ON DELETE CASCADE,
    level INTEGER NOT NULL DEFAULT 1,
    level_tag VARCHAR(50) NOT NULL,
    officer_name VARCHAR(120) NOT NULL,
    department_name VARCHAR(120) NOT NULL,
    ward_name VARCHAR(100) NOT NULL,
    breach_probability DOUBLE PRECISION NOT NULL,
    remaining_label VARCHAR(50) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'active',
    triggered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    acknowledged_at TIMESTAMPTZ,
    resolved_at TIMESTAMPTZ,
    notes TEXT,
    escalation_reason TEXT,
    threshold_crossed VARCHAR(100),
    recommended_action TEXT
);

-- 8. Prediction History
CREATE TABLE IF NOT EXISTS public.prediction_history (
    id SERIAL PRIMARY KEY,
    grievance_id INTEGER NOT NULL REFERENCES public.grievances(id) ON DELETE CASCADE,
    breach_probability DOUBLE PRECISION NOT NULL,
    risk_tier VARCHAR(20) NOT NULL,
    confidence_pct DOUBLE PRECISION NOT NULL,
    dynamic_priority_score DOUBLE PRECISION NOT NULL,
    contributing_factors_json TEXT NOT NULL DEFAULT '[]',
    recommended_action TEXT,
    model_version VARCHAR(50) NOT NULL DEFAULT 'v1.0.0',
    predicted_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 9. Duplicate Links
CREATE TABLE IF NOT EXISTS public.duplicate_links (
    id SERIAL PRIMARY KEY,
    link_code VARCHAR(40) NOT NULL UNIQUE,
    master_grievance_id INTEGER NOT NULL REFERENCES public.grievances(id) ON DELETE CASCADE,
    duplicate_grievance_id INTEGER NOT NULL REFERENCES public.grievances(id) ON DELETE CASCADE,
    similarity_pct DOUBLE PRECISION NOT NULL,
    distance_meters DOUBLE PRECISION NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'pending',
    decided_by_id INTEGER REFERENCES public.users(id) ON DELETE SET NULL,
    decided_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 10. SLA Policies
CREATE TABLE IF NOT EXISTS public.sla_policies (
    id SERIAL PRIMARY KEY,
    policy_code VARCHAR(40) NOT NULL UNIQUE,
    department_id INTEGER NOT NULL REFERENCES public.departments(id) ON DELETE CASCADE,
    category VARCHAR(100) NOT NULL,
    statutory_hours INTEGER NOT NULL DEFAULT 48,
    operational_target_hours INTEGER NOT NULL DEFAULT 24,
    level1_risk_cutoff DOUBLE PRECISION NOT NULL DEFAULT 75.0,
    level2_overdue_minutes INTEGER NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 11. Audit Logs
CREATE TABLE IF NOT EXISTS public.audit_logs (
    id SERIAL PRIMARY KEY,
    log_code VARCHAR(40) NOT NULL UNIQUE,
    actor VARCHAR(150) NOT NULL,
    actor_type VARCHAR(50) NOT NULL,
    action VARCHAR(100) NOT NULL,
    target_id VARCHAR(100) NOT NULL,
    detail TEXT NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 12. Model Metadata
CREATE TABLE IF NOT EXISTS public.model_metadata (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(100) NOT NULL UNIQUE,
    version VARCHAR(50) NOT NULL,
    algorithm VARCHAR(100) NOT NULL,
    roc_auc DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    pr_auc DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    f1_score DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    precision DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    recall DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    feature_importance_json TEXT NOT NULL DEFAULT '[]',
    calibration_json TEXT NOT NULL DEFAULT '[]',
    confusion_matrix_json TEXT NOT NULL DEFAULT '[]',
    trained_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- 13. Knowledge Documents (RAG)
CREATE TABLE IF NOT EXISTS public.knowledge_documents (
    id SERIAL PRIMARY KEY,
    document_id VARCHAR(64) NOT NULL UNIQUE,
    document_name VARCHAR(255) NOT NULL,
    document_type VARCHAR(64) NOT NULL DEFAULT 'policy',
    department VARCHAR(120) NOT NULL DEFAULT 'General Municipal',
    source VARCHAR(255) NOT NULL DEFAULT 'BMC Official Upload',
    version VARCHAR(32) NOT NULL DEFAULT '1.0',
    file_hash VARCHAR(64) NOT NULL,
    file_size_bytes INTEGER NOT NULL DEFAULT 0,
    page_count INTEGER NOT NULL DEFAULT 0,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    storage_path TEXT,
    ingestion_status VARCHAR(32) NOT NULL DEFAULT 'indexed',
    verification_status VARCHAR(32) NOT NULL DEFAULT 'unverified',
    error_message TEXT,
    uploaded_by VARCHAR(150),
    ingestion_timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.knowledge_documents ADD COLUMN IF NOT EXISTS storage_path TEXT;

-- 14. Knowledge Chunks (with pgvector embedding column supporting 384-dim and 768-dim)
CREATE TABLE IF NOT EXISTS public.knowledge_chunks (
    id SERIAL PRIMARY KEY,
    chunk_id VARCHAR(64) NOT NULL UNIQUE,
    document_pk INTEGER NOT NULL REFERENCES public.knowledge_documents(id) ON DELETE CASCADE,
    document_id VARCHAR(64) NOT NULL,
    faiss_id INTEGER,
    chunk_index INTEGER NOT NULL,
    page_number INTEGER,
    section_title VARCHAR(255),
    content TEXT NOT NULL,
    token_count INTEGER NOT NULL DEFAULT 0,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    embedding vector,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.knowledge_chunks ADD COLUMN IF NOT EXISTS embedding vector;
CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_document_pk ON public.knowledge_chunks (document_pk);

-- 15. OTP Verifications
CREATE TABLE IF NOT EXISTS public.otp_verifications (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(64) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL,
    mobile VARCHAR(20) NOT NULL,
    channel VARCHAR(16) NOT NULL,
    target_contact VARCHAR(255) NOT NULL,
    otp_hash VARCHAR(128) NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    resend_available_at TIMESTAMPTZ NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    is_used BOOLEAN NOT NULL DEFAULT FALSE,
    verified_at TIMESTAMPTZ,
    client_ip VARCHAR(64),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_otp_session_mobile ON public.otp_verifications (session_id, mobile);
CREATE INDEX IF NOT EXISTS ix_otp_mobile_created ON public.otp_verifications (mobile, created_at);

-- pgvector Semantic Search RPC (compatible with both 384-dim MiniLM & 768-dim Gemini embeddings)
CREATE OR REPLACE FUNCTION public.match_knowledge_chunks(
    query_embedding vector,
    match_count INTEGER DEFAULT 5,
    min_similarity DOUBLE PRECISION DEFAULT 0.35,
    filter_department TEXT DEFAULT NULL
)
RETURNS TABLE (
    chunk_id VARCHAR(64),
    document_id VARCHAR(64),
    document_name VARCHAR(255),
    document_type VARCHAR(64),
    department VARCHAR(120),
    page_number INTEGER,
    section_title VARCHAR(255),
    verification_status VARCHAR(32),
    content TEXT,
    similarity DOUBLE PRECISION
)
LANGUAGE sql
STABLE
AS $$
    SELECT
        kc.chunk_id,
        kd.document_id,
        kd.document_name,
        kd.document_type,
        kd.department,
        kc.page_number,
        kc.section_title,
        kd.verification_status,
        kc.content,
        (1 - (kc.embedding <=> query_embedding))::DOUBLE PRECISION AS similarity
    FROM public.knowledge_chunks kc
    JOIN public.knowledge_documents kd ON kd.id = kc.document_pk
    WHERE kc.embedding IS NOT NULL
      AND vector_dims(kc.embedding) = vector_dims(query_embedding)
      AND (filter_department IS NULL OR kd.department = filter_department)
      AND (1 - (kc.embedding <=> query_embedding)) >= min_similarity
    ORDER BY kc.embedding <=> query_embedding
    LIMIT match_count;
$$;

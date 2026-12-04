-- CivicPredict Row Level Security (RLS), Storage Buckets, and Realtime Configuration

-- Helper functions resolving authenticated Supabase Auth user -> public.users role & scope
CREATE OR REPLACE FUNCTION public.civic_user_role()
RETURNS TEXT
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT role::TEXT FROM public.users WHERE auth_user_id = auth.uid() AND is_active = TRUE LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION public.civic_user_department_id()
RETURNS INTEGER
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT department_id FROM public.users WHERE auth_user_id = auth.uid() AND is_active = TRUE LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION public.civic_user_ward_id()
RETURNS INTEGER
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT ward_id FROM public.users WHERE auth_user_id = auth.uid() AND is_active = TRUE LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION public.civic_is_admin()
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT COALESCE(
        (SELECT is_superuser OR role::TEXT IN ('system_admin', 'municipal_admin')
         FROM public.users WHERE auth_user_id = auth.uid() AND is_active = TRUE LIMIT 1),
        FALSE
    );
$$;

-- Enable RLS on all 15 tables
ALTER TABLE public.departments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.wards ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.grievances ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.grievance_assignments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.grievance_timeline ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.escalation_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.prediction_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.duplicate_links ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.sla_policies ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.model_metadata ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.knowledge_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.knowledge_chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.otp_verifications ENABLE ROW LEVEL SECURITY;

-- Reference tables (readable by anon/authenticated for portal dropdowns; admin-only write)
DROP POLICY IF EXISTS "departments_read_all" ON public.departments;
CREATE POLICY "departments_read_all" ON public.departments FOR SELECT USING (TRUE);
DROP POLICY IF EXISTS "departments_admin_write" ON public.departments;
CREATE POLICY "departments_admin_write" ON public.departments FOR ALL USING (public.civic_is_admin()) WITH CHECK (public.civic_is_admin());

DROP POLICY IF EXISTS "wards_read_all" ON public.wards;
CREATE POLICY "wards_read_all" ON public.wards FOR SELECT USING (TRUE);
DROP POLICY IF EXISTS "wards_admin_write" ON public.wards;
CREATE POLICY "wards_admin_write" ON public.wards FOR ALL USING (public.civic_is_admin()) WITH CHECK (public.civic_is_admin());

DROP POLICY IF EXISTS "sla_policies_read_auth" ON public.sla_policies;
CREATE POLICY "sla_policies_read_auth" ON public.sla_policies FOR SELECT TO authenticated USING (TRUE);
DROP POLICY IF EXISTS "sla_policies_admin_write" ON public.sla_policies;
CREATE POLICY "sla_policies_admin_write" ON public.sla_policies FOR ALL USING (public.civic_is_admin()) WITH CHECK (public.civic_is_admin());

DROP POLICY IF EXISTS "model_metadata_read_auth" ON public.model_metadata;
CREATE POLICY "model_metadata_read_auth" ON public.model_metadata FOR SELECT TO authenticated USING (TRUE);

-- Users: self-read + admin manage
DROP POLICY IF EXISTS "users_read_self_or_admin" ON public.users;
CREATE POLICY "users_read_self_or_admin" ON public.users
    FOR SELECT TO authenticated
    USING (auth_user_id = auth.uid() OR public.civic_is_admin());
DROP POLICY IF EXISTS "users_admin_write" ON public.users;
CREATE POLICY "users_admin_write" ON public.users
    FOR ALL TO authenticated
    USING (public.civic_is_admin()) WITH CHECK (public.civic_is_admin());

-- Grievances: RBAC scoped (admin = all, dept officer = dept, ward officer = ward)
DROP POLICY IF EXISTS "grievances_rbac_select" ON public.grievances;
CREATE POLICY "grievances_rbac_select" ON public.grievances
    FOR SELECT TO authenticated
    USING (
        public.civic_is_admin()
        OR (public.civic_user_role() = 'department_officer' AND department_id = public.civic_user_department_id())
        OR (public.civic_user_role() = 'ward_officer' AND ward_id = public.civic_user_ward_id())
    );

DROP POLICY IF EXISTS "grievances_rbac_update" ON public.grievances;
CREATE POLICY "grievances_rbac_update" ON public.grievances
    FOR UPDATE TO authenticated
    USING (
        public.civic_is_admin()
        OR (public.civic_user_role() = 'department_officer' AND department_id = public.civic_user_department_id())
        OR (public.civic_user_role() = 'ward_officer' AND ward_id = public.civic_user_ward_id())
    )
    WITH CHECK (
        public.civic_is_admin()
        OR (public.civic_user_role() = 'department_officer' AND department_id = public.civic_user_department_id())
        OR (public.civic_user_role() = 'ward_officer' AND ward_id = public.civic_user_ward_id())
    );

-- Grievance Timeline & Assignments & Escalations & Predictions & Duplicates: follow grievance RBAC
DROP POLICY IF EXISTS "timeline_rbac_select" ON public.grievance_timeline;
CREATE POLICY "timeline_rbac_select" ON public.grievance_timeline
    FOR SELECT TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.grievances g
            WHERE g.id = grievance_id
              AND (
                  public.civic_is_admin()
                  OR (public.civic_user_role() = 'department_officer' AND g.department_id = public.civic_user_department_id())
                  OR (public.civic_user_role() = 'ward_officer' AND g.ward_id = public.civic_user_ward_id())
              )
        )
    );

DROP POLICY IF EXISTS "escalations_rbac_select" ON public.escalation_history;
CREATE POLICY "escalations_rbac_select" ON public.escalation_history
    FOR SELECT TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.grievances g
            WHERE g.id = grievance_id
              AND (
                  public.civic_is_admin()
                  OR (public.civic_user_role() = 'department_officer' AND g.department_id = public.civic_user_department_id())
                  OR (public.civic_user_role() = 'ward_officer' AND g.ward_id = public.civic_user_ward_id())
              )
        )
    );

DROP POLICY IF EXISTS "assignments_rbac_select" ON public.grievance_assignments;
CREATE POLICY "assignments_rbac_select" ON public.grievance_assignments
    FOR SELECT TO authenticated
    USING (public.civic_is_admin() OR officer_id IN (SELECT id FROM public.users WHERE auth_user_id = auth.uid()));

DROP POLICY IF EXISTS "predictions_rbac_select" ON public.prediction_history;
CREATE POLICY "predictions_rbac_select" ON public.prediction_history
    FOR SELECT TO authenticated
    USING (public.civic_is_admin() OR public.civic_user_role() IN ('department_officer', 'ward_officer'));

DROP POLICY IF EXISTS "duplicates_rbac_select" ON public.duplicate_links;
CREATE POLICY "duplicates_rbac_select" ON public.duplicate_links
    FOR SELECT TO authenticated
    USING (public.civic_is_admin() OR public.civic_user_role() IN ('department_officer', 'ward_officer'));

-- Audit Logs: admins only
DROP POLICY IF EXISTS "audit_logs_admin_select" ON public.audit_logs;
CREATE POLICY "audit_logs_admin_select" ON public.audit_logs
    FOR SELECT TO authenticated
    USING (public.civic_is_admin());

-- Knowledge Documents & Chunks: authenticated read all; verified readable for citizen guidance; admin write
DROP POLICY IF EXISTS "knowledge_docs_read" ON public.knowledge_documents;
CREATE POLICY "knowledge_docs_read" ON public.knowledge_documents
    FOR SELECT
    USING (auth.role() = 'authenticated' OR verification_status = 'verified');

DROP POLICY IF EXISTS "knowledge_docs_admin_write" ON public.knowledge_documents;
CREATE POLICY "knowledge_docs_admin_write" ON public.knowledge_documents
    FOR ALL TO authenticated
    USING (public.civic_is_admin()) WITH CHECK (public.civic_is_admin());

DROP POLICY IF EXISTS "knowledge_chunks_read" ON public.knowledge_chunks;
CREATE POLICY "knowledge_chunks_read" ON public.knowledge_chunks
    FOR SELECT
    USING (
        auth.role() = 'authenticated'
        OR EXISTS (
            SELECT 1 FROM public.knowledge_documents kd
            WHERE kd.id = document_pk AND kd.verification_status = 'verified'
        )
    );

-- Note: public.otp_verifications intentionally has NO anon/authenticated policy;
-- only the backend server using service_role / direct DB credentials accesses OTP hashes.

-- Private Storage Buckets
INSERT INTO storage.buckets (id, name, public, file_size_limit)
VALUES
    ('grievance-attachments', 'grievance-attachments', FALSE, 5242880),
    ('rag-documents', 'rag-documents', FALSE, 15728640)
ON CONFLICT (id) DO NOTHING;

DROP POLICY IF EXISTS "storage_rag_auth_read" ON storage.objects;
CREATE POLICY "storage_rag_auth_read" ON storage.objects
    FOR SELECT TO authenticated
    USING (bucket_id = 'rag-documents');

DROP POLICY IF EXISTS "storage_grievance_attach_read" ON storage.objects;
CREATE POLICY "storage_grievance_attach_read" ON storage.objects
    FOR SELECT TO authenticated
    USING (
        bucket_id = 'grievance-attachments'
        AND (public.civic_is_admin() OR public.civic_user_role() IN ('department_officer', 'ward_officer'))
    );

DROP POLICY IF EXISTS "storage_rag_admin_write" ON storage.objects;
CREATE POLICY "storage_rag_admin_write" ON storage.objects
    FOR INSERT TO authenticated
    WITH CHECK (bucket_id = 'rag-documents' AND public.civic_is_admin());

DROP POLICY IF EXISTS "storage_rag_admin_delete" ON storage.objects;
CREATE POLICY "storage_rag_admin_delete" ON storage.objects
    FOR DELETE TO authenticated
    USING (bucket_id IN ('rag-documents', 'grievance-attachments') AND public.civic_is_admin());

DROP POLICY IF EXISTS "storage_grievance_attach_upload" ON storage.objects;
CREATE POLICY "storage_grievance_attach_upload" ON storage.objects
    FOR INSERT TO authenticated
    WITH CHECK (bucket_id = 'grievance-attachments');

-- Enable Supabase Realtime for live dashboard updates
DO $$
BEGIN
    ALTER PUBLICATION supabase_realtime ADD TABLE public.grievances;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$
BEGIN
    ALTER PUBLICATION supabase_realtime ADD TABLE public.grievance_timeline;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$
BEGIN
    ALTER PUBLICATION supabase_realtime ADD TABLE public.escalation_history;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

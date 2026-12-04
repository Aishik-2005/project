export type OfficialStatus =
  | 'In Progress'
  | 'Assigned'
  | 'Pending'
  | 'Escalated'
  | 'Resolved';

export type PriorityTier = 'Critical' | 'High' | 'Medium' | 'Low';
export type RiskTier = 'High' | 'Medium' | 'Low';

export interface ContributingFactor {
  label: string;
  impact: string;
  barPercent: number;
  tone: 'critical' | 'warning' | 'secondary';
}

export interface TimelineEvent {
  id: number;
  title: string;
  detail: string;
  actor: string;
  timestamp: string;
}

export interface DuplicateReference {
  linkId: string;
  complaintId: string;
  similarityPct: number;
  distanceMeters: number;
  summary: string;
  submittedAt: string;
  ward: string;
  status: 'pending' | 'linked' | 'distinct';
}

export interface Grievance {
  id: number;
  complaint_number: string;
  title: string;
  description: string;
  category: string;
  department_id: number;
  department_name: string;
  department_code: string;
  ward_id: number;
  ward_number: string;
  ward_name: string;
  location_label: string;
  latitude: number;
  longitude: number;
  official_status: OfficialStatus;
  priority: PriorityTier;
  risk_tier: RiskTier;
  breach_probability: number;
  confidence_pct: number;
  dynamic_priority_score: number;
  sla_window_hours: number;
  submitted_at: string;
  assigned_at?: string;
  sla_deadline: string;
  resolved_at?: string;
  sla_left_label: string;
  sla_left_minutes: number;
  recommended_action?: string;
  breach_locked?: boolean;
  supervisor_unlocked?: boolean;
  citizen_confirmed_resolved?: boolean | null;
  citizen_feedback_note?: string | null;
  tracking_notification_sent?: boolean | null;
  tracking_notification_channel?: string | null;
  tracking_notification_detail?: string | null;
  contributing_factors: ContributingFactor[];
  timeline: TimelineEvent[];
  duplicate_refs: DuplicateReference[];
}

export interface EscalationAlert {
  id: number;
  alert_code: string;
  grievance_id: number;
  complaint_number: string;
  level: 1 | 2;
  level_tag: string;
  title: string;
  officer_name: string;
  department_name: string;
  ward_name: string;
  breach_probability: number;
  remaining_label: string;
  status: 'active' | 'acknowledged' | 'resolved';
  triggered_at: string;
  notes?: string;
  escalation_reason?: string;
  threshold_crossed?: string;
  recommended_action?: string;
}

export interface EscalationHistoryItem {
  id: number;
  alert_code: string;
  complaint_number: string;
  status: string;
  summary: string;
  timestamp: string;
}

export interface DuplicateCandidate {
  id: number;
  link_code: string;
  master_grievance_id: number;
  master_complaint_number: string;
  duplicate_grievance_id: number;
  duplicate_complaint_number: string;
  similarity_pct: number;
  distance_meters: number;
  summary: string;
  ward_name: string;
  submitted_at: string;
  status: 'pending' | 'linked' | 'distinct';
}

export interface ExecutiveMetrics {
  total_grievances: number;
  pending_grievances: number;
  resolved_grievances: number;
  sla_breaches: number;
  high_risk_count: number;
  avg_resolution_hours: number;
  sla_compliance_pct: number;
  category_distribution?: { category: string; count: number }[];
  escalation_status_distribution?: { status: string; count: number }[];
}

export interface DepartmentAnalyticsItem {
  id: number;
  name: string;
  code: string;
  active_count: number;
  resolved_count: number;
  high_risk_count: number;
  avg_resolution_hours: number;
  sla_compliance_pct: number;
}

export interface WardAnalyticsItem {
  id: number;
  ward_number: string;
  name: string;
  zone: string;
  latitude: number;
  longitude: number;
  active_count: number;
  resolved_count: number;
  high_risk_count: number;
  avg_resolution_hours: number;
  sla_compliance_pct: number;
}

export interface UserProfile {
  id: number;
  email: string;
  full_name: string;
  designation: string;
  role: string;
  department_id?: number;
  ward_id?: number;
  is_active: boolean;
}

export interface SlaPolicy {
  id: number;
  policy_code: string;
  department_id: number;
  department_name: string;
  category: string;
  statutory_hours: number;
  operational_target_hours: number;
  level1_risk_cutoff: number;
  level2_overdue_minutes: number;
  is_active: boolean;
}

export interface AuditLog {
  id: number;
  log_code: string;
  actor: string;
  actor_type: string;
  action: string;
  target_id: string;
  detail: string;
  timestamp: string;
}

export interface PredictionResponse {
  breach_probability: number;
  risk_tier: string;
  confidence_pct: number;
  dynamic_priority_score: number;
  severity_score?: number;
  severity_label?: string;
  contributing_factors: ContributingFactor[];
  recommended_action: string;
  model_version: string;
  predicted_at: string;
}

export interface KnowledgeDocument {
  document_id: string;
  document_name: string;
  document_type: string;
  department: string;
  source: string;
  version: string;
  file_hash: string;
  file_size_bytes: number;
  page_count: number;
  chunk_count: number;
  ingestion_status: string;
  verification_status: string;
  error_message?: string | null;
  uploaded_by?: string | null;
  ingestion_timestamp: string;
}

export interface KnowledgeIngestResult {
  document: KnowledgeDocument;
  duplicate_detected: boolean;
  message: string;
}

export interface KnowledgeCitation {
  document_id: string;
  document_name: string;
  document_type: string;
  department: string;
  page_number?: number | null;
  section_title?: string | null;
  verification_status: string;
  similarity_score: number;
  excerpt: string;
}

export interface SimilarGrievanceMatch {
  grievance_id: number;
  complaint_number: string;
  title: string;
  category: string;
  department_name: string;
  official_status: string;
  similarity_score: number;
  resolution_summary?: string | null;
}

export interface KnowledgeQueryResponse {
  question: string;
  answer: string;
  citations: KnowledgeCitation[];
  similar_grievances: SimilarGrievanceMatch[];
  generation_mode: string;
  insufficient_evidence: boolean;
  conflicting_documents_noted: boolean;
  highest_similarity: number;
  retrieval_latency_ms: number;
  generation_latency_ms: number;
  warning?: string | null;
}

export interface GrievanceExplainResponse {
  grievance_id: number;
  ml_summary: {
    complaint_number: string;
    category: string;
    department_name: string;
    risk_tier: string;
    breach_probability: number;
    dps_score: number;
    recommended_action?: string | null;
    explanation_text?: string | null;
  };
  rag_response: KnowledgeQueryResponse;
}

export interface KnowledgeHealth {
  status: string;
  embedding_model: string;
  embedding_loaded: boolean;
  gemini_configured: boolean;
  gemini_model: string;
  indexed_documents: number;
  indexed_chunks: number;
  faiss_vectors: number;
  relevance_threshold: number;
}

export interface PublicCitizenGuidanceResponse {
  suggested_category: string;
  suggested_department: string;
  guidance_summary: string;
  citations: KnowledgeCitation[];
  insufficient_evidence: boolean;
  generation_mode: string;
}

export interface PublicOtpSendResponse {
  sent: boolean;
  channel: "email" | "sms";
  masked_destination: string;
  expires_in_seconds: number;
  resend_cooldown_seconds: number;
}

export interface PublicOtpVerifyResponse {
  verified: boolean;
  mobile: string;
  email: string;
  verification_token: string;
  expires_in_seconds: number;
}

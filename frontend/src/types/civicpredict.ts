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

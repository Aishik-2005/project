"""Duplicate detection and Analytics schemas."""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict
from app.models.prediction_duplicate import DuplicateStatus


class DuplicateCandidateRead(BaseModel):
    id: int
    link_code: str
    master_grievance_id: int
    master_complaint_number: str
    duplicate_grievance_id: int
    duplicate_complaint_number: str
    similarity_pct: float
    distance_meters: float
    summary: str
    ward_name: str
    submitted_at: datetime
    status: DuplicateStatus

    model_config = ConfigDict(from_attributes=True)


class DuplicateDecisionRequest(BaseModel):
    decision: DuplicateStatus  # linked or distinct
    note: Optional[str] = None


class ExecutiveMetrics(BaseModel):
    total_grievances: int
    pending_grievances: int
    resolved_grievances: int
    sla_breaches: int
    high_risk_count: int
    avg_resolution_hours: float
    sla_compliance_pct: float


class DepartmentAnalyticsItem(BaseModel):
    id: int
    name: str
    code: str
    active_count: int
    resolved_count: int
    high_risk_count: int
    avg_resolution_hours: float
    sla_compliance_pct: float


class WardAnalyticsItem(BaseModel):
    id: int
    ward_number: str
    name: str
    zone: str
    latitude: float
    longitude: float
    active_count: int
    resolved_count: int
    high_risk_count: int
    avg_resolution_hours: float
    sla_compliance_pct: float

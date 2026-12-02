"""Grievance schemas for requests, responses, and timeline."""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.grievance import OfficialStatus, PriorityTier, RiskTier


class ContributingFactorSchema(BaseModel):
    label: str
    impact: str
    barPercent: int
    tone: str  # critical, warning, secondary


class TimelineEventRead(BaseModel):
    id: int
    title: str
    detail: str
    actor: str
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class DuplicateRefSchema(BaseModel):
    linkId: str
    complaintId: str
    similarityPct: float
    distanceMeters: float
    summary: str
    submittedAt: str
    ward: str
    status: str  # pending, linked, distinct


class GrievanceCreate(BaseModel):
    title: str = Field(..., max_length=255)
    description: str
    category: Optional[str] = Field(default="Auto", max_length=100)
    ward_id: int
    department_id: Optional[int] = None
    location_label: str = Field(..., max_length=200)
    latitude: float
    longitude: float
    priority: PriorityTier = PriorityTier.MEDIUM
    sla_window_hours: int = 24
    is_simulated: bool = False
    simulation_run_id: Optional[str] = Field(default=None, max_length=64)


class GrievanceUpdate(BaseModel):
    official_status: Optional[OfficialStatus] = None
    priority: Optional[PriorityTier] = None
    recommended_action: Optional[str] = None
    note: Optional[str] = None


class GrievanceRead(BaseModel):
    id: int
    complaint_number: str
    title: str
    description: str
    category: str
    department_id: int
    department_name: str
    department_code: str
    ward_id: int
    ward_number: str
    ward_name: str
    location_label: str
    latitude: float
    longitude: float
    official_status: OfficialStatus
    priority: PriorityTier
    risk_tier: RiskTier
    breach_probability: float
    confidence_pct: float
    dynamic_priority_score: float
    sla_window_hours: int
    submitted_at: datetime
    assigned_at: Optional[datetime] = None
    sla_deadline: datetime
    resolved_at: Optional[datetime] = None
    sla_left_label: str
    sla_left_minutes: int
    recommended_action: Optional[str] = None
    breach_locked: bool = False
    supervisor_unlocked: bool = False
    citizen_confirmed_resolved: Optional[bool] = None
    citizen_feedback_note: Optional[str] = None
    is_simulated: bool = False
    simulation_run_id: Optional[str] = None
    contributing_factors: List[ContributingFactorSchema] = []
    timeline: List[TimelineEventRead] = []
    duplicate_refs: List[DuplicateRefSchema] = []

    model_config = ConfigDict(from_attributes=True)


class PublicGrievanceRead(BaseModel):
    """Sanitized public schema for Citizen Portal (no internal officer names or breach-lock internals)."""
    id: int
    complaint_number: str
    title: str
    description: str
    category: str
    department_name: str
    ward_number: str
    ward_name: str
    official_status: OfficialStatus
    sla_left_label: str
    submitted_at: datetime
    citizen_confirmed_resolved: Optional[bool] = None
    citizen_feedback_note: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class CitizenFeedbackRequest(BaseModel):
    confirmed_resolved: bool
    comment: Optional[str] = Field(None, max_length=500)


class SupervisorUnlockRequest(BaseModel):
    note: str = Field(..., min_length=3, max_length=500)


class GrievanceFilterParams(BaseModel):
    search: Optional[str] = None
    department_id: Optional[int] = None
    ward_id: Optional[int] = None
    official_status: Optional[OfficialStatus] = None
    priority: Optional[PriorityTier] = None
    risk_tier: Optional[RiskTier] = None
    include_simulated: bool = False
    page: int = 1
    size: int = 20
    sort_by: str = "dynamic_priority_score"  # dynamic_priority_score, submitted_at, breach_probability, sla_deadline
    sort_desc: bool = True

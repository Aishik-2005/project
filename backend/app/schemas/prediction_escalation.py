"""Prediction and Escalation schemas."""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict
from app.models.escalation import EscalationStatus
from app.schemas.grievance import ContributingFactorSchema


class PredictionRequest(BaseModel):
    title: str
    description: str
    category: str
    department_id: int
    ward_id: int
    sla_window_hours: int = 24
    elapsed_hours: float = 0.0
    nearby_duplicates_count: int = 0


class PredictionResponse(BaseModel):
    breach_probability: float
    risk_tier: str
    confidence_pct: float
    dynamic_priority_score: float
    severity_score: float = 0.0
    severity_label: str = "Moderate"
    contributing_factors: List[ContributingFactorSchema]
    recommended_action: str
    model_version: str
    predicted_at: datetime


class EscalationAlertRead(BaseModel):
    id: int
    alert_code: str
    grievance_id: int
    complaint_number: str
    level: int
    level_tag: str
    title: str
    officer_name: str
    department_name: str
    ward_name: str
    breach_probability: float
    remaining_label: str
    status: EscalationStatus
    triggered_at: datetime
    notes: Optional[str] = None
    escalation_reason: Optional[str] = None
    threshold_crossed: Optional[str] = None
    recommended_action: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class EscalationAcknowledgeRequest(BaseModel):
    note: Optional[str] = "Acknowledged by officer."


class EscalationResolveRequest(BaseModel):
    note: Optional[str] = "Resolved and closed."


class EscalationHistoryItemRead(BaseModel):
    id: int
    alert_code: str
    complaint_number: str
    status: str
    summary: str
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)

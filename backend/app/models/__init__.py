"""Database models package."""
from app.models.department_ward import Department, Ward
from app.models.user import User, UserRole
from app.models.grievance import (
    Grievance,
    GrievanceAssignment,
    GrievanceTimeline,
    OfficialStatus,
    PriorityTier,
    RiskTier,
)
from app.models.escalation import EscalationHistory, EscalationStatus
from app.models.prediction_duplicate import (
    PredictionHistory,
    DuplicateLink,
    DuplicateStatus,
)
from app.models.governance import SlaPolicy, AuditLog, ModelMetadata
from app.models.knowledge import (
    DocumentType,
    IngestionStatus,
    KnowledgeChunk,
    KnowledgeDocument,
    VerificationStatus,
)
from app.models.otp import OtpVerification

__all__ = [
    "Department",
    "Ward",
    "User",
    "UserRole",
    "Grievance",
    "GrievanceAssignment",
    "GrievanceTimeline",
    "OfficialStatus",
    "PriorityTier",
    "RiskTier",
    "EscalationHistory",
    "EscalationStatus",
    "PredictionHistory",
    "DuplicateLink",
    "DuplicateStatus",
    "SlaPolicy",
    "AuditLog",
    "ModelMetadata",
    "KnowledgeDocument",
    "KnowledgeChunk",
    "IngestionStatus",
    "VerificationStatus",
    "DocumentType",
    "OtpVerification",
]

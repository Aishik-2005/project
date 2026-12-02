"""Grievance and GrievanceAssignment database models."""
import enum
from datetime import datetime, timezone
from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.department_ward import Department, Ward
    from app.models.escalation import EscalationHistory
    from app.models.prediction_duplicate import DuplicateLink, PredictionHistory
    from app.models.user import User


class OfficialStatus(str, enum.Enum):
    ASSIGNED = "Assigned"
    IN_PROGRESS = "In Progress"
    PENDING = "Pending"
    ESCALATED = "Escalated"
    RESOLVED = "Resolved"


class PriorityTier(str, enum.Enum):
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class RiskTier(str, enum.Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class Grievance(Base, TimestampMixin):
    __tablename__ = "grievances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    complaint_number: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)

    department_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    ward_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("wards.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    location_label: Mapped[str] = mapped_column(String(200), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)

    official_status: Mapped[OfficialStatus] = mapped_column(
        Enum(OfficialStatus, name="official_status_enum", values_callable=lambda x: [e.value for e in x]),
        default=OfficialStatus.ASSIGNED,
        nullable=False,
        index=True,
    )
    priority: Mapped[PriorityTier] = mapped_column(
        Enum(PriorityTier, name="priority_tier_enum", values_callable=lambda x: [e.value for e in x]),
        default=PriorityTier.MEDIUM,
        nullable=False,
        index=True,
    )
    risk_tier: Mapped[RiskTier] = mapped_column(
        Enum(RiskTier, name="risk_tier_enum", values_callable=lambda x: [e.value for e in x]),
        default=RiskTier.LOW,
        nullable=False,
        index=True,
    )

    # ML & SLA Metrics
    breach_probability: Mapped[float] = mapped_column(Float, default=0.0, nullable=False, index=True)
    confidence_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    dynamic_priority_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False, index=True)
    sla_window_hours: Mapped[int] = mapped_column(Integer, default=24, nullable=False)

    # Timestamps
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )
    assigned_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    sla_deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    recommended_action: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Breach-Lock & Citizen Accountability
    breach_locked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    supervisor_unlocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    citizen_confirmed_resolved: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    citizen_feedback_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Simulation Integrity (MiroFish / Synthetic Isolation)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0", nullable=False, index=True)
    simulation_run_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)

    # Relationships
    department: Mapped["Department"] = relationship("Department", back_populates="grievances")
    ward: Mapped["Ward"] = relationship("Ward", back_populates="grievances")
    assignments: Mapped[List["GrievanceAssignment"]] = relationship("GrievanceAssignment", back_populates="grievance")
    timeline: Mapped[List["GrievanceTimeline"]] = relationship("GrievanceTimeline", back_populates="grievance", cascade="all, delete-orphan")
    escalations: Mapped[List["EscalationHistory"]] = relationship("EscalationHistory", back_populates="grievance")
    predictions: Mapped[List["PredictionHistory"]] = relationship("PredictionHistory", back_populates="grievance")
    duplicate_candidates: Mapped[List["DuplicateLink"]] = relationship(
        "DuplicateLink",
        foreign_keys="DuplicateLink.master_grievance_id",
        back_populates="master_grievance",
    )

    __table_args__ = (
        Index("ix_grievances_dept_status", "department_id", "official_status"),
        Index("ix_grievances_ward_status", "ward_id", "official_status"),
        Index("ix_grievances_risk_deadline", "breach_probability", "sla_deadline"),
    )


class GrievanceAssignment(Base, TimestampMixin):
    __tablename__ = "grievance_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    grievance_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("grievances.id", ondelete="CASCADE"), nullable=False, index=True
    )
    officer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    grievance: Mapped["Grievance"] = relationship("Grievance", back_populates="assignments")
    officer: Mapped["User"] = relationship("User", back_populates="assigned_grievances")


class GrievanceTimeline(Base, TimestampMixin):
    __tablename__ = "grievance_timeline"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    grievance_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("grievances.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    detail: Mapped[str] = mapped_column(Text, nullable=False)
    actor: Mapped[str] = mapped_column(String(120), default="System")
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    grievance: Mapped["Grievance"] = relationship("Grievance", back_populates="timeline")

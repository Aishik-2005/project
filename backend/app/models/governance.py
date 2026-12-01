"""SLA Policy, Audit Log, and Model Metadata database models."""
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional
from sqlalchemy import (
    Boolean,
    DateTime,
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
    from app.models.department_ward import Department


class SlaPolicy(Base, TimestampMixin):
    __tablename__ = "sla_policies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    policy_code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    department_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("departments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    statutory_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    operational_target_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    level1_risk_cutoff: Mapped[float] = mapped_column(Float, default=75.0, nullable=False)
    level2_overdue_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    department: Mapped["Department"] = relationship("Department", back_populates="sla_policies")


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    log_code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    actor: Mapped[str] = mapped_column(String(150), nullable=False)
    actor_type: Mapped[str] = mapped_column(String(50), nullable=False)  # Officer, ML Engine, Escalation Worker, System
    action: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    target_id: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    detail: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )


class ModelMetadata(Base, TimestampMixin):
    __tablename__ = "model_metadata"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    model_name: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    model_type: Mapped[str] = mapped_column(String(50), nullable=False)  # classifier, sla_predictor, duplicate_detector
    version: Mapped[str] = mapped_column(String(50), nullable=False)
    metrics_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    artifact_path: Mapped[str] = mapped_column(String(255), nullable=False)
    trained_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        Index("ix_model_active_type", "is_active", "model_type"),
    )

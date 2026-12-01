"""Escalation history and active alerts database models."""
import enum
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional
from sqlalchemy import (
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
    from app.models.grievance import Grievance


class EscalationStatus(str, enum.Enum):
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class EscalationHistory(Base, TimestampMixin):
    __tablename__ = "escalation_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    alert_code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    grievance_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("grievances.id", ondelete="CASCADE"), nullable=False, index=True
    )
    level: Mapped[int] = mapped_column(Integer, nullable=False)  # 1 or 2
    level_tag: Mapped[str] = mapped_column(String(80), nullable=False)
    officer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    breach_probability: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[EscalationStatus] = mapped_column(
        Enum(EscalationStatus, name="escalation_status_enum", values_callable=lambda x: [e.value for e in x]),
        default=EscalationStatus.ACTIVE,
        nullable=False,
        index=True,
    )

    triggered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    grievance: Mapped["Grievance"] = relationship("Grievance", back_populates="escalations")

    __table_args__ = (
        Index("ix_escalation_status_level", "status", "level"),
    )

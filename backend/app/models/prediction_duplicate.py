"""Prediction History and Duplicate Link database models."""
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
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.grievance import Grievance


class PredictionHistory(Base, TimestampMixin):
    __tablename__ = "prediction_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    grievance_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("grievances.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_version: Mapped[str] = mapped_column(String(50), nullable=False, default="v1.0-prod")
    breach_probability: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_pct: Mapped[float] = mapped_column(Float, default=90.0, nullable=False)
    risk_tier: Mapped[str] = mapped_column(String(20), nullable=False)
    dynamic_priority_score: Mapped[float] = mapped_column(Float, nullable=False)
    contributing_factors_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    recommended_action: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    predicted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )

    # Relationships
    grievance: Mapped["Grievance"] = relationship("Grievance", back_populates="predictions")


class DuplicateStatus(str, enum.Enum):
    PENDING = "pending"
    LINKED = "linked"
    DISTINCT = "distinct"


class DuplicateLink(Base, TimestampMixin):
    __tablename__ = "duplicate_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    link_code: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    master_grievance_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("grievances.id", ondelete="CASCADE"), nullable=False, index=True
    )
    duplicate_grievance_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("grievances.id", ondelete="CASCADE"), nullable=False, index=True
    )

    similarity_score: Mapped[float] = mapped_column(Float, nullable=False)  # 0 to 1
    distance_meters: Mapped[float] = mapped_column(Float, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[DuplicateStatus] = mapped_column(
        Enum(DuplicateStatus, name="duplicate_status_enum", values_callable=lambda x: [e.value for e in x]),
        default=DuplicateStatus.PENDING,
        nullable=False,
        index=True,
    )
    decided_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    master_grievance: Mapped["Grievance"] = relationship(
        "Grievance", foreign_keys=[master_grievance_id], back_populates="duplicate_candidates"
    )
    duplicate_grievance: Mapped["Grievance"] = relationship(
        "Grievance", foreign_keys=[duplicate_grievance_id]
    )

    __table_args__ = (
        Index("ix_duplicate_status_similarity", "status", "similarity_score"),
    )

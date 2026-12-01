"""User and Role database models."""
import enum
from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import Boolean, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.department_ward import Department, Ward
    from app.models.grievance import GrievanceAssignment


class UserRole(str, enum.Enum):
    SYSTEM_ADMIN = "System Administrator"
    MUNICIPAL_ADMIN = "Municipal Administrator"
    DEPARTMENT_OFFICER = "Department Officer"
    WARD_OFFICER = "Ward Officer"
    SUPERVISOR = "Supervisor"


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    phone_number: Mapped[Optional[str]] = mapped_column(String(20), unique=True, index=True, nullable=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    designation: Mapped[str] = mapped_column(String(120), default="Municipal Officer")
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role_enum", values_callable=lambda x: [e.value for e in x]),
        default=UserRole.DEPARTMENT_OFFICER,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)

    department_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("departments.id", ondelete="SET NULL"), nullable=True
    )
    ward_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("wards.id", ondelete="SET NULL"), nullable=True
    )

    # Relationships
    department: Mapped[Optional["Department"]] = relationship("Department", back_populates="users")
    ward: Mapped[Optional["Ward"]] = relationship("Ward", back_populates="users")
    assigned_grievances: Mapped[List["GrievanceAssignment"]] = relationship(
        "GrievanceAssignment", back_populates="officer"
    )

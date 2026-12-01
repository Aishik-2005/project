"""Governance API router: Audit Logs and SLA Policies."""
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, require_roles
from app.database.session import get_db
from app.models.governance import AuditLog, SlaPolicy
from app.models.user import User, UserRole
from app.schemas.common import ResponseEnvelope

router = APIRouter(tags=["Governance & Audit"])


class AuditLogRead(BaseModel):
    id: int
    log_code: str
    actor: str
    actor_type: str
    action: str
    target_id: str
    detail: str
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class SlaPolicyRead(BaseModel):
    id: int
    policy_code: str
    department_id: int
    department_name: str
    category: str
    statutory_hours: int
    operational_target_hours: int
    level1_risk_cutoff: float
    level2_overdue_minutes: int
    is_active: bool


class SlaPolicyUpdate(BaseModel):
    level1_risk_cutoff: Optional[float] = Field(None, ge=50.0, le=95.0)
    operational_target_hours: Optional[int] = Field(None, ge=1, le=168)
    is_active: Optional[bool] = None


@router.get("/audit-logs", response_model=ResponseEnvelope[List[AuditLogRead]])
async def list_audit_logs(
    action: Optional[str] = None,
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve immutable municipal audit logs."""
    query = select(AuditLog).order_by(desc(AuditLog.timestamp)).limit(limit)
    if action:
        query = query.where(AuditLog.action == action)
    res = await db.execute(query)
    logs = res.scalars().all()
    return ResponseEnvelope(
        data=[AuditLogRead.model_validate(l) for l in logs],
        message="Audit logs retrieved",
    )


@router.get("/sla-policies", response_model=ResponseEnvelope[List[SlaPolicyRead]])
async def list_sla_policies(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List operational SLA policies and statutory service deadlines."""
    query = select(SlaPolicy).options(selectinload(SlaPolicy.department)).order_by(SlaPolicy.id)
    res = await db.execute(query)
    policies = res.scalars().all()
    data = [
        SlaPolicyRead(
            id=p.id,
            policy_code=p.policy_code,
            department_id=p.department_id,
            department_name=p.department.name if p.department else "Municipal Wing",
            category=p.category,
            statutory_hours=p.statutory_hours,
            operational_target_hours=p.operational_target_hours,
            level1_risk_cutoff=p.level1_risk_cutoff,
            level2_overdue_minutes=p.level2_overdue_minutes,
            is_active=p.is_active,
        )
        for p in policies
    ]
    return ResponseEnvelope(data=data, message="SLA policies retrieved")


@router.patch("/sla-policies/{policy_id}", response_model=ResponseEnvelope[SlaPolicyRead])
async def update_sla_policy(
    policy_id: int,
    body: SlaPolicyUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_roles([UserRole.SYSTEM_ADMIN, UserRole.MUNICIPAL_ADMIN])
    ),
):
    """Update operational SLA thresholds (Admin only)."""
    query = select(SlaPolicy).options(selectinload(SlaPolicy.department)).where(SlaPolicy.id == policy_id)
    res = await db.execute(query)
    policy = res.scalars().first()
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"SLA Policy {policy_id} not found",
        )

    if body.level1_risk_cutoff is not None:
        policy.level1_risk_cutoff = body.level1_risk_cutoff
    if body.operational_target_hours is not None:
        policy.operational_target_hours = body.operational_target_hours
    if body.is_active is not None:
        policy.is_active = body.is_active

    now = datetime.now(timezone.utc)
    audit = AuditLog(
        log_code=f"AUD-{int(now.timestamp()) % 100000:05d}",
        actor=f"{current_user.full_name} ({current_user.designation})",
        actor_type="Officer",
        action="SLA_POLICY_UPDATED",
        target_id=policy.policy_code,
        detail=f"Updated Level 1 cutoff to {policy.level1_risk_cutoff}%, operational target to {policy.operational_target_hours}h.",
        timestamp=now,
    )
    db.add(audit)
    await db.commit()

    return ResponseEnvelope(
        data=SlaPolicyRead(
            id=policy.id,
            policy_code=policy.policy_code,
            department_id=policy.department_id,
            department_name=policy.department.name if policy.department else "Municipal Wing",
            category=policy.category,
            statutory_hours=policy.statutory_hours,
            operational_target_hours=policy.operational_target_hours,
            level1_risk_cutoff=policy.level1_risk_cutoff,
            level2_overdue_minutes=policy.level2_overdue_minutes,
            is_active=policy.is_active,
        ),
        message="SLA policy updated",
    )

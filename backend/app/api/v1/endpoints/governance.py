
"""Governance API router: Audit Logs and SLA Policies."""

import json
import logging

from datetime import datetime, timezone
from typing import List, Optional
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    Query,
    status,
)

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)

from sqlalchemy import desc, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, require_roles
from app.database.session import get_db

from app.models.governance import AuditLog, SlaPolicy
from app.models.user import User, UserRole

from app.schemas.common import ResponseEnvelope


logger = logging.getLogger(__name__)

router = APIRouter(tags=["Governance & Audit"])


# --------------------------------------------------
# RESPONSE SCHEMAS
# --------------------------------------------------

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


# --------------------------------------------------
# REQUEST SCHEMAS
# --------------------------------------------------

class SlaPolicyUpdate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    level1_risk_cutoff: Optional[float] = Field(
        None,
        ge=50.0,
        le=95.0,
    )

    operational_target_hours: Optional[int] = Field(
        None,
        ge=1,
        le=168,
    )

    is_active: Optional[bool] = None


# --------------------------------------------------
# AUTHORIZATION
# --------------------------------------------------

def require_audit_access(
    user: User = Depends(
        require_roles([
            UserRole.SYSTEM_ADMIN,
            UserRole.MUNICIPAL_ADMIN,
        ])
    ),
):
    return user


# --------------------------------------------------
# RESPONSE HELPER
# --------------------------------------------------

def serialize_sla_policy(policy: SlaPolicy) -> SlaPolicyRead:

    return SlaPolicyRead(
        id=policy.id,
        policy_code=policy.policy_code,
        department_id=policy.department_id,
        department_name=(
            policy.department.name
            if policy.department
            else "Municipal Wing"
        ),
        category=policy.category,
        statutory_hours=policy.statutory_hours,
        operational_target_hours=policy.operational_target_hours,
        level1_risk_cutoff=policy.level1_risk_cutoff,
        level2_overdue_minutes=policy.level2_overdue_minutes,
        is_active=policy.is_active,
    )


# --------------------------------------------------
# AUDIT LOGS
# --------------------------------------------------

@router.get(
    "/audit-logs",
    response_model=ResponseEnvelope[List[AuditLogRead]],
)
async def list_audit_logs(

    action: Optional[str] = Query(None, max_length=100),

    offset: int = Query(0, ge=0),

    limit: int = Query(50, ge=1, le=200),

    start_date: Optional[datetime] = None,

    end_date: Optional[datetime] = None,

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(require_audit_access),

):
    """Retrieve municipal audit logs."""

    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Start date cannot be after end date",
        )

    query = select(AuditLog)

    if action:
        query = query.where(AuditLog.action == action)

    if start_date:
        query = query.where(
            AuditLog.timestamp >= start_date
        )

    if end_date:
        query = query.where(
            AuditLog.timestamp <= end_date
        )

    query = (
        query
        .order_by(
            desc(AuditLog.timestamp),
            desc(AuditLog.id),
        )
        .offset(offset)
        .limit(limit)
    )

    result = await db.execute(query)

    logs = result.scalars().all()

    return ResponseEnvelope(
        data=[
            AuditLogRead.model_validate(log)
            for log in logs
        ],
        message="Audit logs retrieved successfully",
    )


# --------------------------------------------------
# SLA POLICY LIST
# --------------------------------------------------

@router.get(
    "/sla-policies",
    response_model=ResponseEnvelope[List[SlaPolicyRead]],
)
async def list_sla_policies(

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(get_current_user),

):
    """Retrieve operational SLA policies."""

    query = (
        select(SlaPolicy)
        .options(selectinload(SlaPolicy.department))
        .order_by(SlaPolicy.id)
    )

    result = await db.execute(query)

    policies = result.scalars().all()

    data = [
        serialize_sla_policy(policy)
        for policy in policies
    ]

    return ResponseEnvelope(
        data=data,
        message="SLA policies retrieved successfully",
    )


# --------------------------------------------------
# SLA POLICY UPDATE
# --------------------------------------------------

@router.patch(
    "/sla-policies/{policy_id}",
    response_model=ResponseEnvelope[SlaPolicyRead],
)
async def update_sla_policy(

    policy_id: int = Path(..., gt=0),

    body: SlaPolicyUpdate = ...,

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(
        require_roles([
            UserRole.SYSTEM_ADMIN,
            UserRole.MUNICIPAL_ADMIN,
        ])
    ),

):
    """Update SLA thresholds and create an audit record."""

    # Reject empty updates
    if not body.model_fields_set:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field must be provided",
        )

    query = (
        select(SlaPolicy)
        .options(selectinload(SlaPolicy.department))
        .where(SlaPolicy.id == policy_id)
    )

    result = await db.execute(query)

    policy = result.scalars().first()

    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="SLA policy not found",
        )

    # Capture original values
    changes = {}

    fields = [
        "level1_risk_cutoff",
        "operational_target_hours",
        "is_active",
    ]

    for field in fields:

        new_value = getattr(body, field)

        if field not in body.model_fields_set:
            continue

        old_value = getattr(policy, field)

        if old_value != new_value:

            changes[field] = {
                "old": old_value,
                "new": new_value,
            }

    if not changes:
        return ResponseEnvelope(
            data=serialize_sla_policy(policy),
            message="No changes detected",
        )

    # Apply changes
    for field, change in changes.items():

        setattr(
            policy,
            field,
            change["new"],
        )

    now = datetime.now(timezone.utc)

    # Create detailed audit record
    audit = AuditLog(
        log_code=f"AUD-{uuid4().hex.upper()}",
        actor=(
            f"{current_user.full_name} "
            f"({current_user.designation})"
        ),
        actor_type="Administrator",
        action="SLA_POLICY_UPDATED",
        target_id=policy.policy_code,
        detail=json.dumps(
            {
                "policy_code": policy.policy_code,
                "changed_fields": changes,
            },
            default=str,
        ),
        timestamp=now,
    )

    db.add(audit)

    try:

        # Save policy and audit together
        await db.commit()

        await db.refresh(policy)

        logger.info(
            "SLA policy updated: policy=%s admin=%s fields=%s",
            policy.policy_code,
            current_user.id,
            list(changes.keys()),
        )

    except SQLAlchemyError:

        await db.rollback()

        logger.exception(
            "Failed to update SLA policy: id=%s",
            policy_id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update SLA policy",
        )

    return ResponseEnvelope(
        data=serialize_sla_policy(policy),
        message="SLA policy updated successfully",
    )


"""Improved Escalations API router."""

import logging

from typing import List

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)

from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database.session import get_db

from app.models.user import User

from app.schemas.common import ResponseEnvelope

from app.schemas.prediction_escalation import (
    EscalationAcknowledgeRequest,
    EscalationAlertRead,
    EscalationHistoryItemRead,
    EscalationResolveRequest,
)

from app.services.escalation_service import EscalationService


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/escalations",
    tags=["Escalations"],
)


# --------------------------------------------------
# AUTHORIZATION
# --------------------------------------------------

def require_escalation_access(user: User):

    allowed_roles = {
        "System Administrator",
        "Municipal Administrator",
        "Department Officer",
        "Ward Officer",
        "Supervisor",
    }

    role = getattr(user.role, "value", user.role)

    if not user.is_superuser and role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access escalations",
        )


def require_escalation_management(user: User):

    allowed_roles = {
        "System Administrator",
        "Municipal Administrator",
        "Department Officer",
        "Ward Officer",
        "Supervisor",
    }

    role = getattr(user.role, "value", user.role)

    if not user.is_superuser and role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to manage escalations",
        )


# --------------------------------------------------
# ACTIVE ESCALATIONS
# --------------------------------------------------

@router.get(
    "",
    response_model=ResponseEnvelope[List[EscalationAlertRead]],
)
async def list_active_escalations(
    limit: int = Query(50, ge=1, le=200),

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(get_current_user),
):
    """Retrieve active municipal escalation alerts."""

    require_escalation_access(current_user)

    alerts = await EscalationService.list_active_alerts(db)
    alerts = alerts[:limit]

    return ResponseEnvelope(
        data=alerts,
        message="Active escalations retrieved successfully",
    )


# --------------------------------------------------
# ESCALATION HISTORY
# --------------------------------------------------

@router.get(
    "/history",
    response_model=ResponseEnvelope[List[EscalationHistoryItemRead]],
)
async def get_escalation_history(
    limit: int = Query(50, ge=1, le=200),

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(get_current_user),
):
    """Retrieve escalation history."""

    require_escalation_access(current_user)

    history = await EscalationService.list_history(
        db,
        limit=limit,
    )

    return ResponseEnvelope(
        data=history,
        message="Escalation history retrieved successfully",
    )


# --------------------------------------------------
# ACKNOWLEDGE ESCALATION
# --------------------------------------------------

@router.post(
    "/{escalation_id}/acknowledge",
    response_model=ResponseEnvelope[EscalationAlertRead],
)
async def acknowledge_escalation(
    escalation_id: int,

    body: EscalationAcknowledgeRequest,

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(get_current_user),
):
    """Acknowledge an escalation alert."""

    require_escalation_management(current_user)

    if escalation_id <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid escalation ID",
        )

    officer_name = (
        f"{current_user.full_name} "
        f"({current_user.designation})"
    )

    updated = await EscalationService.acknowledge_alert(
        db,
        escalation_id,
        officer_name=officer_name,
        note=body.note,
    )

    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Escalation alert not found",
        )

    logger.info(
        "Escalation acknowledged: id=%s officer=%s",
        escalation_id,
        current_user.id,
    )

    return ResponseEnvelope(
        data=updated,
        message="Escalation acknowledged successfully",
    )


# --------------------------------------------------
# RESOLVE ESCALATION
# --------------------------------------------------

@router.post(
    "/{escalation_id}/resolve",
    response_model=ResponseEnvelope[EscalationAlertRead],
)
async def resolve_escalation(
    escalation_id: int,

    body: EscalationResolveRequest,

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(get_current_user),
):
    """Resolve an escalation and its associated grievance."""

    require_escalation_management(current_user)

    if escalation_id <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid escalation ID",
        )

    officer_name = (
        f"{current_user.full_name} "
        f"({current_user.designation})"
    )

    updated = await EscalationService.resolve_alert(
        db,
        escalation_id,
        officer_name=officer_name,
        note=body.note,
    )

    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Escalation alert not found",
        )

    logger.info(
        "Escalation resolved: id=%s officer=%s",
        escalation_id,
        current_user.id,
    )

    return ResponseEnvelope(
        data=updated,
        message="Escalation resolved and closed",
    )


# --------------------------------------------------
# MANUAL ESCALATION TRIGGER
# --------------------------------------------------

@router.post(
    "/trigger",
    response_model=ResponseEnvelope[EscalationAlertRead],
)
async def manual_trigger_escalation(
    grievance_id: int = Query(..., gt=0),

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(get_current_user),
):
    """Manually trigger escalation for a high-risk grievance."""

    require_escalation_management(current_user)

    officer_name = (
        f"{current_user.full_name} "
        f"({current_user.designation})"
    )

    alert = await EscalationService.trigger_proactive_escalation(
        db,
        grievance_id=grievance_id,
        officer_name=officer_name,
    )

    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Grievance not found or escalation unavailable",
        )

    logger.warning(
        "Manual escalation triggered: grievance=%s officer=%s",
        grievance_id,
        current_user.id,
    )

    return ResponseEnvelope(
        data=alert,
        message="Proactive escalation triggered successfully",
    )

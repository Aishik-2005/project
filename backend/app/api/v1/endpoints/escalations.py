"""Escalations API router."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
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

router = APIRouter(prefix="/escalations", tags=["Escalations"])


@router.get("", response_model=ResponseEnvelope[List[EscalationAlertRead]])
async def list_active_escalations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve all active proactive (Level 1) and overdue (Level 2) escalation alerts."""
    alerts = await EscalationService.list_active_alerts(db)
    return ResponseEnvelope(data=alerts, message="Active escalations retrieved")


@router.get("/history", response_model=ResponseEnvelope[List[EscalationHistoryItemRead]])
async def get_escalation_history(
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve resolution and acknowledgment history for past municipal escalations."""
    history = await EscalationService.list_history(db, limit=limit)
    return ResponseEnvelope(data=history, message="Escalation history retrieved")


@router.post("/{escalation_id}/acknowledge", response_model=ResponseEnvelope[EscalationAlertRead])
async def acknowledge_escalation(
    escalation_id: int,
    body: EscalationAcknowledgeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Acknowledge proactive escalation alert by responsible officer."""
    officer_name = f"{current_user.full_name} ({current_user.designation})"
    updated = await EscalationService.acknowledge_alert(
        db, escalation_id, officer_name=officer_name, note=body.note
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Escalation alert ID {escalation_id} not found",
        )
    return ResponseEnvelope(data=updated, message="Escalation acknowledged")


@router.post("/{escalation_id}/resolve", response_model=ResponseEnvelope[EscalationAlertRead])
async def resolve_escalation(
    escalation_id: int,
    body: EscalationResolveRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Resolve escalation alert and mark associated grievance as resolved."""
    officer_name = f"{current_user.full_name} ({current_user.designation})"
    updated = await EscalationService.resolve_alert(
        db, escalation_id, officer_name=officer_name, note=body.note
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Escalation alert ID {escalation_id} not found",
        )
    return ResponseEnvelope(data=updated, message="Escalation resolved and closed")


@router.post("/trigger", response_model=ResponseEnvelope[EscalationAlertRead])
async def manual_trigger_escalation(
    grievance_id: int = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Manually dispatch proactive escalation for high-risk complaint."""
    officer_name = f"{current_user.full_name} ({current_user.designation})"
    alert = await EscalationService.trigger_proactive_escalation(
        db, grievance_id=grievance_id, officer_name=officer_name
    )
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Grievance ID {grievance_id} not found",
        )
    return ResponseEnvelope(data=alert, message="Proactive escalation triggered")

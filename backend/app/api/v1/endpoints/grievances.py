"""Grievances API router with RBAC scoping, Breach-Lock Unlock, and Citizen Feedback."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_roles
from app.database.session import get_db
from app.models.grievance import OfficialStatus, PriorityTier, RiskTier
from app.models.user import User, UserRole
from app.schemas.common import PaginatedResponse, ResponseEnvelope
from app.schemas.grievance import (
    CitizenFeedbackRequest,
    GrievanceCreate,
    GrievanceFilterParams,
    GrievanceRead,
    GrievanceUpdate,
    SupervisorUnlockRequest,
)
from app.services.grievance_service import GrievanceService

router = APIRouter(prefix="/grievances", tags=["Grievances"])


@router.get("/public/track", response_model=ResponseEnvelope[List[GrievanceRead]])
async def public_citizen_track(
    db: AsyncSession = Depends(get_db),
):
    """Public citizen grievance tracker (no PII exposed)."""
    filters = GrievanceFilterParams(page=1, size=20, sort_by="submitted_at", sort_desc=True)
    items, _ = await GrievanceService.list_grievances(db, filters)
    return ResponseEnvelope(data=items, message="Citizen tracking list fetched")


@router.post("/public/submit", response_model=ResponseEnvelope[GrievanceRead], status_code=status.HTTP_201_CREATED)
async def public_citizen_submit(
    body: GrievanceCreate,
    db: AsyncSession = Depends(get_db),
):
    """Public citizen grievance submission without requiring officer login."""
    created = await GrievanceService.create_grievance(db, body, actor_name="Citizen Portal")
    return ResponseEnvelope(data=created, message="Your grievance has been registered")


@router.get("", response_model=ResponseEnvelope[PaginatedResponse[GrievanceRead]])
async def list_grievances(
    search: Optional[str] = None,
    department_id: Optional[int] = None,
    ward_id: Optional[int] = None,
    official_status: Optional[OfficialStatus] = None,
    priority: Optional[PriorityTier] = None,
    risk_tier: Optional[RiskTier] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    sort_by: str = Query("dynamic_priority_score"),
    sort_desc: bool = Query(True),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List grievances with RBAC department/ward scoping, filtering, sorting, and pagination."""
    effective_dept = department_id
    effective_ward = ward_id

    if not current_user.is_superuser:
        if current_user.role == UserRole.DEPARTMENT_OFFICER and current_user.department_id:
            effective_dept = current_user.department_id
        elif current_user.role == UserRole.WARD_OFFICER and current_user.ward_id:
            effective_ward = current_user.ward_id

    filters = GrievanceFilterParams(
        search=search,
        department_id=effective_dept,
        ward_id=effective_ward,
        official_status=official_status,
        priority=priority,
        risk_tier=risk_tier,
        page=page,
        size=size,
        sort_by=sort_by,
        sort_desc=sort_desc,
    )
    items, total = await GrievanceService.list_grievances(db, filters)
    total_pages = max(1, (total + size - 1) // size)

    return ResponseEnvelope(
        data=PaginatedResponse(
            items=items,
            total=total,
            page=page,
            size=size,
            pages=total_pages,
        ),
        message="Grievances retrieved successfully",
    )


@router.get("/{grievance_id}", response_model=ResponseEnvelope[GrievanceRead])
async def get_grievance(
    grievance_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get grievance by internal ID or complaint number."""
    if grievance_id.isdigit():
        grievance = await GrievanceService.get_by_id(db, int(grievance_id))
    else:
        grievance = await GrievanceService.get_by_complaint_number(db, grievance_id)

    if not grievance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Grievance {grievance_id} not found",
        )
    if current_user.role == UserRole.WARD_OFFICER and current_user.ward_id and grievance.ward_id != current_user.ward_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this ward")
    if current_user.role == UserRole.DEPARTMENT_OFFICER and current_user.department_id and grievance.department_id != current_user.department_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized for this department")
    return ResponseEnvelope(data=grievance, message="Grievance details fetched")


@router.post("", response_model=ResponseEnvelope[GrievanceRead], status_code=status.HTTP_201_CREATED)
async def create_grievance(
    body: GrievanceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Register new municipal grievance: auto-classifies category, predicts SLA risk & DPS, and detects duplicates."""
    actor_name = f"{current_user.full_name} ({current_user.designation})"
    created = await GrievanceService.create_grievance(db, body, actor_name=actor_name)
    return ResponseEnvelope(data=created, message="Grievance created and scored successfully")


@router.patch("/{grievance_id}", response_model=ResponseEnvelope[GrievanceRead])
async def update_grievance(
    grievance_id: int,
    body: GrievanceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update grievance status or notes (enforces terminal-state and breach-lock invariants)."""
    actor_name = f"{current_user.full_name} ({current_user.designation})"
    actor_role = "System Administrator" if current_user.is_superuser else current_user.role.value
    try:
        updated = await GrievanceService.update_grievance(
            db, grievance_id, body, actor_name=actor_name, actor_role=actor_role
        )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))

    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Grievance ID {grievance_id} not found",
        )
    return ResponseEnvelope(data=updated, message="Grievance updated successfully")


@router.post("/{grievance_id}/unlock", response_model=ResponseEnvelope[GrievanceRead])
async def unlock_breach_locked_grievance(
    grievance_id: int,
    body: SupervisorUnlockRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_roles([UserRole.SYSTEM_ADMIN, UserRole.MUNICIPAL_ADMIN, UserRole.SUPERVISOR])
    ),
):
    """Supervisor/Admin release for breach-locked overdue grievances."""
    supervisor_name = f"{current_user.full_name} ({current_user.designation})"
    updated = await GrievanceService.unlock_breach_lock(
        db, grievance_id, supervisor_name=supervisor_name, note=body.note
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Grievance ID {grievance_id} not found",
        )
    return ResponseEnvelope(data=updated, message="Breach-lock released by supervisor")


@router.post("/{grievance_id}/citizen-feedback", response_model=ResponseEnvelope[GrievanceRead])
async def submit_citizen_feedback(
    grievance_id: int,
    body: CitizenFeedbackRequest,
    db: AsyncSession = Depends(get_db),
):
    """Citizen confirmation or dispute of grievance resolution."""
    updated = await GrievanceService.submit_citizen_feedback(
        db,
        grievance_id=grievance_id,
        confirmed_resolved=body.confirmed_resolved,
        comment=body.comment,
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Grievance ID {grievance_id} not found",
        )
    return ResponseEnvelope(data=updated, message="Citizen feedback recorded")

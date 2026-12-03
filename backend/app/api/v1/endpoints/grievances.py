
"""Improved Grievances API router."""

import logging

from typing import List, Optional

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)

from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_roles
from app.database.session import get_db

from app.models.grievance import (
    OfficialStatus,
    PriorityTier,
    RiskTier,
)

from app.models.user import User, UserRole

from app.schemas.common import (
    PaginatedResponse,
    ResponseEnvelope,
)

from app.schemas.grievance import (
    CitizenFeedbackRequest,
    GrievanceCreate,
    GrievanceFilterParams,
    GrievanceRead,
    GrievanceUpdate,
    PublicGrievanceRead,
    SupervisorUnlockRequest,
)

from app.services.grievance_service import GrievanceService


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/grievances",
    tags=["Grievances"],
)


# --------------------------------------------------
# AUTHORIZATION HELPERS
# --------------------------------------------------

def get_role(user: User) -> str:
    return getattr(user.role, "value", user.role)


def check_grievance_access(
    user: User,
    grievance,
) -> None:
    """Enforce role and jurisdiction-based access."""

    role = get_role(user)

    if user.is_superuser or role in {
        UserRole.SYSTEM_ADMIN.value,
        UserRole.MUNICIPAL_ADMIN.value,
    }:
        return

    if role == UserRole.DEPARTMENT_OFFICER.value:

        if (
            not user.department_id
            or grievance.department_id != user.department_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized for this department",
            )

        return

    if role == UserRole.WARD_OFFICER.value:

        if (
            not user.ward_id
            or grievance.ward_id != user.ward_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized for this ward",
            )

        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You are not authorized to access this grievance",
    )


# --------------------------------------------------
# PUBLIC GRIEVANCE SUBMISSION
# --------------------------------------------------

@router.post(
    "/public/submit",
    response_model=ResponseEnvelope[PublicGrievanceRead],
    status_code=status.HTTP_201_CREATED,
)
async def public_citizen_submit(
    body: GrievanceCreate,

    db: AsyncSession = Depends(get_db),
):
    """Register a grievance through the public citizen portal."""

    created = await GrievanceService.create_grievance(
        db,
        body,
        actor_name="Citizen Portal",
    )

    logger.info(
        "Public grievance submitted: grievance_id=%s",
        created.id,
    )

    return ResponseEnvelope(
        data=PublicGrievanceRead.model_validate(created),
        message="Your grievance has been registered successfully",
    )


@router.get(
    "/public/track",
    response_model=ResponseEnvelope[List[PublicGrievanceRead]],
)
async def public_citizen_track(
    search: Optional[str] = Query(None, max_length=200),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve sanitized public grievances for the Citizen Portal tracker."""
    filters = GrievanceFilterParams(search=search, page=1, size=20)
    items, _ = await GrievanceService.list_grievances(db, filters)
    return ResponseEnvelope(
        data=[PublicGrievanceRead.model_validate(item) for item in items],
        message="Public grievances retrieved successfully",
    )


# --------------------------------------------------
# INTERNAL GRIEVANCE LIST
# --------------------------------------------------

@router.get(
    "",
    response_model=ResponseEnvelope[
        PaginatedResponse[GrievanceRead]
    ],
)
async def list_grievances(

    search: Optional[str] = Query(None, max_length=200),

    department_id: Optional[int] = Query(None, gt=0),

    ward_id: Optional[int] = Query(None, gt=0),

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
    """Retrieve grievances with jurisdiction-based RBAC."""

    role = get_role(current_user)

    effective_dept = department_id
    effective_ward = ward_id

    if role == UserRole.DEPARTMENT_OFFICER.value:

        if not current_user.department_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No department assigned to this account",
            )

        if (
            department_id is not None
            and department_id != current_user.department_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot access another department",
            )

        effective_dept = current_user.department_id

    elif role == UserRole.WARD_OFFICER.value:

        if not current_user.ward_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No ward assigned to this account",
            )

        if (
            ward_id is not None
            and ward_id != current_user.ward_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot access another ward",
            )

        effective_ward = current_user.ward_id

    elif not (
        current_user.is_superuser
        or role in {
            UserRole.SYSTEM_ADMIN.value,
            UserRole.MUNICIPAL_ADMIN.value,
            UserRole.SUPERVISOR.value,
        }
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to list grievances",
        )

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

    items, total = await GrievanceService.list_grievances(
        db,
        filters,
    )

    return ResponseEnvelope(
        data=PaginatedResponse(
            items=items,
            total=total,
            page=page,
            size=size,
            pages=max(1, (total + size - 1) // size),
        ),
        message="Grievances retrieved successfully",
    )


# --------------------------------------------------
# GET SINGLE GRIEVANCE
# --------------------------------------------------

@router.get(
    "/{grievance_id}",
    response_model=ResponseEnvelope[GrievanceRead],
)
async def get_grievance(

    grievance_id: str,

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(get_current_user),

):
    """Retrieve a grievance with access control."""

    if grievance_id.isdigit():

        grievance = await GrievanceService.get_by_id(
            db,
            int(grievance_id),
        )

    else:

        grievance = await GrievanceService.get_by_complaint_number(
            db,
            grievance_id,
        )

    if not grievance:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Grievance not found",
        )

    check_grievance_access(
        current_user,
        grievance,
    )

    return ResponseEnvelope(
        data=grievance,
        message="Grievance details retrieved",
    )


# --------------------------------------------------
# INTERNAL GRIEVANCE CREATION
# --------------------------------------------------

@router.post(
    "",
    response_model=ResponseEnvelope[GrievanceRead],
    status_code=status.HTTP_201_CREATED,
)
async def create_grievance(

    body: GrievanceCreate,

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(get_current_user),

):
    """Create a grievance through the authenticated portal."""

    actor_name = (
        f"{current_user.full_name} "
        f"({current_user.designation})"
    )

    created = await GrievanceService.create_grievance(
        db,
        body,
        actor_name=actor_name,
    )

    logger.info(
        "Grievance created: id=%s actor=%s",
        created.id,
        current_user.id,
    )

    return ResponseEnvelope(
        data=created,
        message="Grievance created successfully",
    )


# --------------------------------------------------
# UPDATE GRIEVANCE
# --------------------------------------------------

@router.patch(
    "/{grievance_id}",
    response_model=ResponseEnvelope[GrievanceRead],
)
async def update_grievance(

    grievance_id: int,

    body: GrievanceUpdate,

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(get_current_user),

):
    """Update a grievance with jurisdiction checks."""

    grievance = await GrievanceService.get_by_id(
        db,
        grievance_id,
    )

    if not grievance:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Grievance not found",
        )

    check_grievance_access(
        current_user,
        grievance,
    )

    actor_name = (
        f"{current_user.full_name} "
        f"({current_user.designation})"
    )

    actor_role = (
        "System Administrator"
        if current_user.is_superuser
        else get_role(current_user)
    )

    try:

        updated = await GrievanceService.update_grievance(
            db,
            grievance_id,
            body,
            actor_name=actor_name,
            actor_role=actor_role,
        )

    except PermissionError as exc:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )

    if not updated:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Grievance not found",
        )

    return ResponseEnvelope(
        data=updated,
        message="Grievance updated successfully",
    )


# --------------------------------------------------
# BREACH-LOCK UNLOCK
# --------------------------------------------------

@router.post(
    "/{grievance_id}/unlock",
    response_model=ResponseEnvelope[GrievanceRead],
)
async def unlock_breach_locked_grievance(

    grievance_id: int,

    body: SupervisorUnlockRequest,

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(
        require_roles([
            UserRole.SYSTEM_ADMIN,
            UserRole.MUNICIPAL_ADMIN,
            UserRole.SUPERVISOR,
        ])
    ),

):
    """Allow authorized supervisors to release breach locks."""

    updated = await GrievanceService.unlock_breach_lock(
        db,
        grievance_id,
        supervisor_name=(
            f"{current_user.full_name} "
            f"({current_user.designation})"
        ),
        note=body.note,
    )

    if not updated:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Grievance not found",
        )

    logger.warning(
        "Breach lock released: grievance=%s supervisor=%s",
        grievance_id,
        current_user.id,
    )

    return ResponseEnvelope(
        data=updated,
        message="Breach lock released successfully",
    )


# --------------------------------------------------
# CITIZEN FEEDBACK
# --------------------------------------------------

@router.post(
    "/{grievance_id}/citizen-feedback",
    response_model=ResponseEnvelope[GrievanceRead],
)
async def submit_citizen_feedback(
    grievance_id: int,
    body: CitizenFeedbackRequest,
    db: AsyncSession = Depends(get_db),
):
    """Submit citizen resolution confirmation or dispute from the public Citizen Portal."""

    updated = await GrievanceService.submit_citizen_feedback(
        db,
        grievance_id=grievance_id,
        confirmed_resolved=body.confirmed_resolved,
        comment=body.comment,
    )

    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Grievance not found",
        )

    return ResponseEnvelope(
        data=updated,
        message="Citizen feedback recorded successfully",
    )

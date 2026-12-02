
"""Improved Duplicates API router."""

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

from app.api.deps import get_current_user
from app.database.session import get_db

from app.models.user import User

from app.schemas.common import ResponseEnvelope

from app.schemas.duplicate_analytics import (
    DuplicateCandidateRead,
    DuplicateDecisionRequest,
)

from app.services.duplicate_service import DuplicateService


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/duplicates",
    tags=["Duplicates"],
)


# --------------------------------------------------
# ROLE AUTHORIZATION
# --------------------------------------------------

def require_duplicate_access(user: User) -> None:
    """Allow authorized municipal personnel."""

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
            detail="You are not authorized to access duplicate complaints",
        )


def require_duplicate_decision_access(user: User) -> None:
    """Only authorized personnel can make duplicate decisions."""

    allowed_roles = {
        "System Administrator",
        "Municipal Administrator",
        "Department Officer",
        "Supervisor",
    }

    role = getattr(user.role, "value", user.role)

    if not user.is_superuser and role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to decide duplicate complaints",
        )


# --------------------------------------------------
# LIST DUPLICATE CANDIDATES
# --------------------------------------------------

@router.get(
    "",
    response_model=ResponseEnvelope[List[DuplicateCandidateRead]],
)
async def list_duplicate_candidates(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(get_current_user),
):
    """Retrieve potential duplicate complaints."""

    require_duplicate_access(current_user)

    candidates = await DuplicateService.list_candidates(db)
    candidates = candidates[skip : skip + limit]

    return ResponseEnvelope(
        data=candidates,
        message="Duplicate candidates retrieved successfully",
    )


# --------------------------------------------------
# DECIDE DUPLICATE CANDIDATE
# --------------------------------------------------

@router.post(
    "/{link_id}/decision",
    response_model=ResponseEnvelope[DuplicateCandidateRead],
)
async def decide_duplicate_candidate(
    link_id: int,

    body: DuplicateDecisionRequest,

    db: AsyncSession = Depends(get_db),

    current_user: User = Depends(get_current_user),
):
    """Approve or reject a potential duplicate after officer review."""

    require_duplicate_decision_access(current_user)

    if link_id <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid duplicate candidate ID",
        )

    officer_name = (
        f"{current_user.full_name} "
        f"({current_user.designation})"
    )

    try:

        updated = await DuplicateService.decide_link(
            db,
            link_id=link_id,
            decision=body.decision,
            user_id=current_user.id,
            user_name=officer_name,
            note=body.note,
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Duplicate candidate not found",
        )

    logger.info(
        "Duplicate decision recorded: link_id=%s officer_id=%s decision=%s",
        link_id,
        current_user.id,
        body.decision.value,
    )

    return ResponseEnvelope(
        data=updated,
        message=(
            f"Duplicate decision recorded: "
            f"{body.decision.value}"
        ),
    )

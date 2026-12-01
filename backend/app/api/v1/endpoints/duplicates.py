"""Duplicates API router."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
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

router = APIRouter(prefix="/duplicates", tags=["Duplicates"])


@router.get("", response_model=ResponseEnvelope[List[DuplicateCandidateRead]])
async def list_duplicate_candidates(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List potential duplicate complaints requiring human-in-the-loop validation."""
    candidates = await DuplicateService.list_candidates(db)
    return ResponseEnvelope(data=candidates, message="Duplicate candidates retrieved")


@router.post("/{link_id}/decision", response_model=ResponseEnvelope[DuplicateCandidateRead])
async def decide_duplicate_candidate(
    link_id: int,
    body: DuplicateDecisionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Mark duplicate candidate as 'linked' or 'distinct' with officer confirmation."""
    officer_name = f"{current_user.full_name} ({current_user.designation})"
    updated = await DuplicateService.decide_link(
        db,
        link_id=link_id,
        decision=body.decision,
        user_id=current_user.id,
        user_name=officer_name,
        note=body.note,
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Duplicate candidate ID {link_id} not found",
        )
    return ResponseEnvelope(data=updated, message=f"Duplicate decision recorded: {body.decision.value}")

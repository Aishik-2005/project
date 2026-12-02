
"""Improved Authentication API router."""

import logging
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.database.session import get_db
from app.api.deps import get_current_user
from app.models.user import User

from app.schemas.auth import (
    LoginRequest,
    RefreshTokenRequest,
    Token,
    UserRead,
)

from app.schemas.common import ResponseEnvelope


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# --------------------------------------------------
# PHONE NUMBER NORMALIZATION
# --------------------------------------------------

def _normalize_phone(raw: str) -> str:

    digits = "".join(ch for ch in raw if ch.isdigit())

    if len(digits) == 10:
        return f"+91{digits}"

    if len(digits) == 12 and digits.startswith("91"):
        return f"+{digits}"

    if raw.strip().startswith("+"):
        return f"+{digits}"

    return raw.strip()


# --------------------------------------------------
# TOKEN GENERATION
# --------------------------------------------------

def _generate_tokens(user: User) -> Token:

    access_token = create_access_token(
        subject=user.id,
        role=user.role.value,
        department_id=user.department_id,
        ward_id=user.ward_id,
    )

    refresh_token = create_refresh_token(
        subject=user.id
    )

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@router.post(
    "/login",
    response_model=ResponseEnvelope[Token]
)
async def login(
    credentials: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    """Authenticate using email or mobile number."""

    raw_id = (credentials.identifier or "").strip()

    if not raw_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email or mobile number is required",
        )

    normalized_phone = _normalize_phone(raw_id)

    conditions = [
        func.lower(User.email) == raw_id.lower()
    ]

    if "@" not in raw_id:
        conditions.extend([
            User.phone_number == raw_id,
            User.phone_number == normalized_phone,
        ])

    result = await db.execute(
        select(User).where(or_(*conditions))
    )

    user = result.scalars().first()

    if not user or not verify_password(
        credentials.password,
        user.hashed_password
    ):
        logger.warning("Authentication failed")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email/phone number or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account has been deactivated",
        )

    tokens = _generate_tokens(user)

    logger.info("User login successful: user_id=%s", user.id)

    return ResponseEnvelope(
        data=tokens,
        message="Login successful",
    )


# --------------------------------------------------
# DEMO LOGIN
# --------------------------------------------------

@router.post(
    "/demo",
    response_model=ResponseEnvelope[Token]
)
async def demo_login(
    db: AsyncSession = Depends(get_db),
):
    """Allow demo access only when explicitly enabled."""

    if not settings.DEMO_LOGIN_ENABLED:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demo login is unavailable",
        )

    result = await db.execute(
        select(User).where(
            User.email == "demo@gmail.com"
        )
    )

    user = result.scalars().first()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demo account is unavailable",
        )

    return ResponseEnvelope(
        data=_generate_tokens(user),
        message="Demo login successful",
    )


# --------------------------------------------------
# REFRESH TOKEN
# --------------------------------------------------

@router.post(
    "/refresh",
    response_model=ResponseEnvelope[Token]
)
async def refresh_token(
    body: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """Generate new tokens using a valid refresh token."""

    payload = decode_token(body.refresh_token)

    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    user_id = payload.get("sub")

    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
        )

    result = await db.execute(
        select(User).where(User.id == user_id)
    )

    user = result.scalars().first()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User is no longer active",
        )

    return ResponseEnvelope(
        data=_generate_tokens(user),
        message="Token refreshed successfully",
    )


# --------------------------------------------------
# CURRENT USER PROFILE
# --------------------------------------------------

@router.get(
    "/me",
    response_model=ResponseEnvelope[UserRead]
)
async def get_me(
    current_user: User = Depends(get_current_user),
):
    """Retrieve authenticated user profile."""

    return ResponseEnvelope(
        data=UserRead.model_validate(current_user),
        message="User profile fetched successfully",
    )

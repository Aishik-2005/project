"""Authentication API router."""
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, RefreshTokenRequest, Token, UserRead
from app.schemas.common import ResponseEnvelope

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _normalize_phone(raw: str) -> str:
    digits = "".join(ch for ch in raw if ch.isdigit())
    if len(digits) == 10:
        return f"+91{digits}"
    if raw.startswith("+"):
        return f"+{digits}"
    return raw.strip()


@router.post("/login", response_model=ResponseEnvelope[Token])
async def login(credentials: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Authenticate officer with Email/Gmail OR Mobile Number and password."""
    raw_id = (credentials.identifier or "").strip()
    normalized_phone = _normalize_phone(raw_id)

    res = await db.execute(
        select(User).where(
            or_(
                User.email == raw_id.lower(),
                User.phone_number == raw_id,
                User.phone_number == normalized_phone,
            )
        )
    )
    user = res.scalars().first()

    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email/phone number or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Officer account has been deactivated",
        )

    access_token = create_access_token(
        subject=user.id,
        role=user.role.value,
        department_id=user.department_id,
        ward_id=user.ward_id,
    )
    refresh_token = create_refresh_token(subject=user.id)

    return ResponseEnvelope(
        data=Token(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        ),
        message="Login successful",
    )


@router.post("/demo", response_model=ResponseEnvelope[Token])
async def demo_login(db: AsyncSession = Depends(get_db)):
    """Sign in directly to the seeded Demo Municipal Officer account."""
    res = await db.execute(select(User).where(User.email == "demo@gmail.com"))
    user = res.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demo account is not initialized",
        )

    access_token = create_access_token(
        subject=user.id,
        role=user.role.value,
        department_id=user.department_id,
        ward_id=user.ward_id,
    )
    refresh_token = create_refresh_token(subject=user.id)

    return ResponseEnvelope(
        data=Token(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        ),
        message="Demo login successful",
    )


@router.post("/refresh", response_model=ResponseEnvelope[Token])
async def refresh_token(body: RefreshTokenRequest, db: AsyncSession = Depends(get_db)):
    """Issue a new access token using a valid refresh token."""
    payload = decode_token(body.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    user_id = payload.get("sub")
    res = await db.execute(select(User).where(User.id == int(user_id)))
    user = res.scalars().first()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User no longer active",
        )

    access_token = create_access_token(
        subject=user.id,
        role=user.role.value,
        department_id=user.department_id,
        ward_id=user.ward_id,
    )
    new_refresh = create_refresh_token(subject=user.id)

    return ResponseEnvelope(
        data=Token(
            access_token=access_token,
            refresh_token=new_refresh,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        ),
        message="Token refreshed successfully",
    )


@router.get("/me", response_model=ResponseEnvelope[UserRead])
async def get_me(current_user: User = Depends(get_current_user)):
    """Retrieve profile and permissions for the currently authenticated officer."""
    return ResponseEnvelope(
        data=UserRead.model_validate(current_user),
        message="Officer profile fetched",
    )

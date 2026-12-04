"""Security utilities: password hashing, JWT encoding and verification."""
from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Union
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against the stored bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Generate bcrypt hash for a plain password."""
    return pwd_context.hash(password)


def create_access_token(
    subject: Union[str, Any],
    role: str,
    department_id: Optional[int] = None,
    ward_id: Optional[int] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create signed JWT access token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "role": role,
        "department_id": department_id,
        "ward_id": ward_id,
        "type": "access",
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def create_refresh_token(subject: Union[str, Any]) -> str:
    """Create signed JWT refresh token."""
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "type": "refresh",
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Optional[dict]:
    """Decode and validate a JWT token payload."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None


def create_citizen_verification_token(
    session_id: str,
    full_name: str,
    email: str,
    mobile: str,
    channel: str,
) -> str:
    """Create a short-lived JWT bound to verified citizen contact details and session."""
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.OTP_VERIFICATION_TOKEN_MINUTES)
    payload = {
        "exp": expire,
        "sub": f"citizen:{mobile}",
        "session_id": session_id,
        "full_name": full_name,
        "email": email.lower(),
        "mobile": mobile,
        "channel": channel,
        "type": "citizen_otp_verification",
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def verify_citizen_verification_token(
    token: str,
    session_id: str,
    mobile: Optional[str] = None,
    email: Optional[str] = None,
) -> Optional[dict]:
    """Validate citizen OTP verification token and contact/session bindings."""
    payload = decode_token(token)
    if not payload or payload.get("type") != "citizen_otp_verification":
        return None
    if payload.get("session_id") != session_id:
        return None
    if mobile and payload.get("mobile") != mobile:
        return None
    if email and payload.get("email") != email.strip().lower():
        return None
    return payload

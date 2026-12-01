"""Authentication schemas."""
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, model_validator
from app.models.user import UserRole


class LoginRequest(BaseModel):
    identifier: Optional[str] = None  # Email/Gmail or Phone Number
    email: Optional[EmailStr] = None  # Backward-compatible alias
    password: str

    @model_validator(mode="after")
    def check_identifier(self):
        if not self.identifier and not self.email:
            raise ValueError("Either email/Gmail or phone number is required")
        if not self.identifier and self.email:
            self.identifier = str(self.email)
        return self


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenPayload(BaseModel):
    sub: Optional[str] = None
    role: Optional[str] = None
    department_id: Optional[int] = None
    ward_id: Optional[int] = None
    type: Optional[str] = None


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    phone_number: Optional[str] = None
    full_name: str
    designation: str
    role: UserRole
    department_id: Optional[int] = None
    ward_id: Optional[int] = None
    is_active: bool


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    designation: str = "Municipal Officer"
    role: UserRole = UserRole.DEPARTMENT_OFFICER
    department_id: Optional[int] = None
    ward_id: Optional[int] = None

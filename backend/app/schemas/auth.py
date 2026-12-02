"""Authentication and user account schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.domain import UserRole


class LoginRequest(BaseModel):
    """Credentials payload for admin or operator login."""

    model_config = ConfigDict(str_strip_whitespace=True)

    username: str = Field(..., min_length=3, max_length=64)
    password: str = Field(..., min_length=4, max_length=128)


class UserCreate(BaseModel):
    """Payload to register a new system user."""

    model_config = ConfigDict(str_strip_whitespace=True)

    username: str = Field(..., min_length=3, max_length=64)
    full_name: str = Field(..., min_length=2, max_length=120)
    email: Optional[str] = Field(default=None, max_length=160)
    password: str = Field(..., min_length=6, max_length=128)
    role: UserRole = Field(default=UserRole.OPERATOR)
    is_active: bool = Field(default=True)


class UserOut(BaseModel):
    """Public user representation (never includes password hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    full_name: str
    email: Optional[str] = None
    role: UserRole
    is_active: bool = True
    demo_tag: Optional[str] = None
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT bearer token response."""

    access_token: str
    token_type: str = Field(default="bearer")
    expires_in: Optional[int] = Field(default=None, ge=1)
    user: Optional[UserOut] = None

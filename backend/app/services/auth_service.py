"""Authentication, user lookup, and JWT token issuance service."""

from datetime import datetime, timezone
from typing import Any

from pymongo.database import Database

from app.core.config import settings
from app.core.exceptions import ConflictException, ForbiddenException, NotFoundException, UnauthorizedException
from app.core.security import create_access_token, hash_password, verify_password
from app.models.domain import UserRole
from app.schemas.auth import TokenResponse, UserCreate, UserOut


def _to_user_out(user_doc: dict[str, Any]) -> UserOut:
    """Convert a MongoDB user document into a public UserOut schema."""
    return UserOut(
        id=str(user_doc.get("_id") or user_doc.get("id") or user_doc["username"]),
        username=user_doc["username"],
        full_name=user_doc["full_name"],
        email=user_doc.get("email"),
        role=UserRole(str(user_doc.get("role", UserRole.OPERATOR.value)).lower()),
        is_active=user_doc.get("is_active", True),
        demo_tag=user_doc.get("demo_tag"),
        created_at=user_doc.get("created_at") or datetime.now(timezone.utc),
    )


def get_user_by_username(db: Database, username: str) -> UserOut:
    """Look up a user by username or email."""
    user_doc = db["users"].find_one({"$or": [{"username": username}, {"email": username}]})
    if not user_doc:
        raise NotFoundException(f"User '{username}' not found")
    return _to_user_out(user_doc)


def authenticate_user(
    db: Database,
    username: str,
    password: str,
    required_role: UserRole | None = None,
) -> TokenResponse:
    """Verify credentials, enforce optional role restriction, and issue a JWT token."""
    user_doc = db["users"].find_one({"$or": [{"username": username}, {"email": username}]})
    if not user_doc:
        raise UnauthorizedException("Invalid username or password")

    stored_hash = user_doc.get("hashed_password") or user_doc.get("password_hash") or ""
    if not verify_password(password, stored_hash):
        raise UnauthorizedException("Invalid username or password")

    if user_doc.get("is_active") is False:
        raise ForbiddenException("User account is inactive")

    user_role = str(user_doc.get("role", UserRole.OPERATOR.value)).lower()
    if required_role is not None and user_role != required_role.value:
        raise ForbiddenException(f"User does not have required '{required_role.value}' role")

    access_token = create_access_token(
        subject=user_doc["username"],
        role=user_role,
    )
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_to_user_out(user_doc),
    )


def create_user(db: Database, payload: UserCreate) -> UserOut:
    """Register a new admin or operator user account."""
    existing = db["users"].find_one({"username": payload.username})
    if existing:
        raise ConflictException(f"Username '{payload.username}' already exists")

    if payload.email:
        email_owner = db["users"].find_one({"email": payload.email})
        if email_owner:
            raise ConflictException(f"Email '{payload.email}' is already registered")

    now = datetime.now(timezone.utc)
    doc: dict[str, Any] = {
        "username": payload.username,
        "full_name": payload.full_name,
        "email": payload.email,
        "hashed_password": hash_password(payload.password),
        "role": payload.role.value,
        "is_active": payload.is_active,
        "demo_tag": None,
        "created_at": now,
        "updated_at": now,
    }
    result = db["users"].insert_one(doc)
    doc["_id"] = result.inserted_id
    return _to_user_out(doc)

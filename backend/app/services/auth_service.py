"""Authentication, user lookup, and JWT token issuance service."""

from datetime import datetime, timezone
from typing import Any

from pymongo.database import Database

from app.core.config import settings
from app.core.exceptions import ConflictException, ForbiddenException, NotFoundException, UnauthorizedException
from app.core.security import create_access_token, hash_password, verify_password
from app.models.domain import UserRole
from app.repositories import UserRepository
from app.schemas.auth import TokenResponse, UserCreate, UserOut
from app.services.audit_service import safe_record_audit_log


def _to_user_out(user_doc: dict[str, Any]) -> UserOut:
    """Convert a MongoDB user document into a public UserOut schema."""
    return UserOut(
        id=str(user_doc.get("id") or user_doc.get("_id") or user_doc["username"]),
        username=user_doc["username"],
        full_name=user_doc.get("full_name") or user_doc["username"],
        email=user_doc.get("email"),
        role=UserRole(str(user_doc.get("role", UserRole.OPERATOR.value)).lower()),
        is_active=user_doc.get("is_active", True),
        demo_tag=user_doc.get("demo_tag"),
        created_at=user_doc.get("created_at") or datetime.now(timezone.utc),
    )


def get_user_by_username(db: Database, username: str) -> UserOut:
    """Look up a user by username or email."""
    repo = UserRepository(db)
    user_doc = repo.find_by_username_or_email(username)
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
    repo = UserRepository(db)
    user_doc = repo.find_by_username_or_email(username)
    if not user_doc:
        safe_record_audit_log(
            db,
            action="auth.login",
            resource_type="user",
            resource_id=username,
            actor={"id": username, "username": username, "role": None},
            details={"reason": "user_not_found"},
            status="failure",
        )
        raise UnauthorizedException("Invalid username or password")

    user_role = str(user_doc.get("role", UserRole.OPERATOR.value)).lower()
    actor = {
        "id": str(user_doc.get("id") or user_doc.get("_id") or user_doc["username"]),
        "username": user_doc["username"],
        "role": user_role,
    }

    stored_hash = user_doc.get("hashed_password") or user_doc.get("password_hash") or ""
    if not verify_password(password, stored_hash):
        safe_record_audit_log(
            db,
            action="auth.login",
            resource_type="user",
            resource_id=user_doc["username"],
            actor=actor,
            details={"reason": "invalid_password"},
            status="failure",
        )
        raise UnauthorizedException("Invalid username or password")

    if user_doc.get("is_active") is False:
        safe_record_audit_log(
            db,
            action="auth.login",
            resource_type="user",
            resource_id=user_doc["username"],
            actor=actor,
            details={"reason": "inactive_account"},
            status="failure",
        )
        raise ForbiddenException("User account is inactive")

    if required_role is not None and user_role != required_role.value:
        safe_record_audit_log(
            db,
            action="auth.login",
            resource_type="user",
            resource_id=user_doc["username"],
            actor=actor,
            details={"reason": "role_mismatch", "required_role": required_role.value},
            status="failure",
        )
        raise ForbiddenException(f"User does not have required '{required_role.value}' role")

    access_token = create_access_token(
        subject=user_doc["username"],
        role=user_role,
    )
    safe_record_audit_log(
        db,
        action="auth.login",
        resource_type="user",
        resource_id=user_doc["username"],
        actor=actor,
        details={"role": user_role},
        status="success",
    )
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_to_user_out(user_doc),
    )


def create_user(
    db: Database,
    payload: UserCreate,
    actor: dict[str, Any] | None = None,
) -> UserOut:
    """Register a new admin or operator user account."""
    repo = UserRepository(db)
    existing = repo.find_by_username(payload.username)
    if existing:
        raise ConflictException(f"Username '{payload.username}' already exists")

    if payload.email:
        email_owner = repo.find_by_email(payload.email)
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
    created = repo.create_user(doc)
    user_out = _to_user_out(created)

    safe_record_audit_log(
        db,
        action="auth.user_register",
        resource_type="user",
        resource_id=user_out.username,
        actor=actor,
        details={"role": user_out.role.value, "is_active": user_out.is_active},
        status="success",
    )
    return user_out

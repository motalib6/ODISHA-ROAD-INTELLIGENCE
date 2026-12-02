"""Authentication and user management endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, status
from pymongo.database import Database

from app.core.security import get_current_user, require_roles
from app.database.mongodb import get_db
from app.models.domain import UserRole
from app.schemas.auth import LoginRequest, TokenResponse, UserCreate, UserOut
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse, summary="Authenticate admin or operator")
def login(payload: LoginRequest, db: Database = Depends(get_db)) -> TokenResponse:
    """Authenticate any active user and return a JWT bearer token."""
    return auth_service.authenticate_user(db, payload.username, payload.password)


@router.post("/admin/login", response_model=TokenResponse, summary="Authenticate admin user")
def admin_login(payload: LoginRequest, db: Database = Depends(get_db)) -> TokenResponse:
    """Authenticate an administrator account and return a JWT bearer token."""
    return auth_service.authenticate_user(
        db,
        payload.username,
        payload.password,
        required_role=UserRole.ADMIN,
    )


@router.post("/operator/login", response_model=TokenResponse, summary="Authenticate operator user")
def operator_login(payload: LoginRequest, db: Database = Depends(get_db)) -> TokenResponse:
    """Authenticate a traffic operator account and return a JWT bearer token."""
    return auth_service.authenticate_user(
        db,
        payload.username,
        payload.password,
        required_role=UserRole.OPERATOR,
    )


@router.get("/me", response_model=UserOut, summary="Get current authenticated user")
def get_me(
    current_user: dict[str, Any] = Depends(get_current_user),
    db: Database = Depends(get_db),
) -> UserOut:
    """Return the profile of the currently authenticated user."""
    return auth_service.get_user_by_username(db, current_user["username"])


@router.post(
    "/users",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user (admin only)",
)
def create_user(
    payload: UserCreate,
    _admin: dict[str, Any] = Depends(require_roles([UserRole.ADMIN.value])),
    db: Database = Depends(get_db),
) -> UserOut:
    """Create a new admin or operator user account."""
    return auth_service.create_user(db, payload)

"""Password hashing, JWT token utilities, and role-based auth dependencies."""

from collections.abc import Callable, Iterable
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from pymongo.database import Database

from app.core.config import settings
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.database.mongodb import get_db

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    if not hashed_password:
        return False
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(
    subject: str | dict[str, Any],
    role: str | None = None,
    expires_delta: timedelta | None = None,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """Create a signed JWT access token."""
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))

    if isinstance(subject, dict):
        to_encode = dict(subject)
    else:
        to_encode = {"sub": str(subject)}

    if role is not None:
        to_encode["role"] = role
    if extra_claims:
        to_encode.update(extra_claims)

    to_encode.setdefault("iat", now)
    to_encode["exp"] = expire

    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except JWTError as exc:
        raise UnauthorizedException("Invalid or expired authentication token") from exc

    if not payload.get("sub"):
        raise UnauthorizedException("Authentication token missing subject")
    return payload


def _sanitize_user(user_doc: dict[str, Any]) -> dict[str, Any]:
    sanitized = dict(user_doc)
    if "_id" in sanitized:
        sanitized["id"] = str(sanitized.pop("_id"))
    sanitized.pop("hashed_password", None)
    sanitized.pop("password_hash", None)
    return sanitized


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    """Resolve the currently authenticated user from the Bearer JWT token."""
    if credentials is None or not credentials.credentials:
        raise UnauthorizedException("Authentication credentials were not provided")

    payload = decode_access_token(credentials.credentials)
    subject = str(payload["sub"])

    user_doc = db["users"].find_one(
        {"$or": [{"username": subject}, {"user_id": subject}, {"email": subject}]}
    )
    if not user_doc:
        raise UnauthorizedException("Authenticated user no longer exists")

    if user_doc.get("is_active") is False:
        raise ForbiddenException("User account is inactive")

    user = _sanitize_user(user_doc)
    user.setdefault("role", payload.get("role", "operator"))
    return user


def require_roles(allowed_roles: Iterable[str]) -> Callable[..., dict[str, Any]]:
    """Return a FastAPI dependency enforcing that current_user has an allowed role."""
    allowed = {str(role).lower() for role in allowed_roles}

    def _role_dependency(current_user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
        user_role = str(current_user.get("role", "")).lower()
        if user_role not in allowed:
            raise ForbiddenException(
                f"Role '{user_role or 'unknown'}' is not permitted for this operation"
            )
        return current_user

    return _role_dependency

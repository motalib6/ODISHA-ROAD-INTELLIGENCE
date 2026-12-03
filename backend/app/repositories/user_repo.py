"""Repository for the `users` collection."""

from typing import Any

from pymongo import ASCENDING
from pymongo.database import Database

from app.repositories.base import BaseRepository


class UserRepository(BaseRepository):
    """Data access layer for `users` documents."""

    collection_name = "users"

    def __init__(self, db: Database) -> None:
        super().__init__(db, self.collection_name)

    def find_by_username(self, username: str) -> dict[str, Any] | None:
        """Fetch a user by exact username."""
        return self.find_one({"username": username})

    def find_by_email(self, email: str) -> dict[str, Any] | None:
        """Fetch a user by email address."""
        return self.find_one({"email": email})

    def find_by_username_or_email(self, identifier: str) -> dict[str, Any] | None:
        """Fetch a user by either username or email."""
        return self.find_one({"$or": [{"username": identifier}, {"email": identifier}]})

    def create_user(self, user_doc: dict[str, Any]) -> dict[str, Any]:
        """Insert a new user document with UTC timestamps."""
        return self.insert_one(user_doc)

    def list_users(
        self,
        role: str | None = None,
        is_active: bool | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """List users with optional role and active-status filters."""
        query: dict[str, Any] = {}
        if role is not None:
            query["role"] = role
        if is_active is not None:
            query["is_active"] = is_active
        return self.find_many(query, sort=[("username", ASCENDING)], skip=skip, limit=limit)

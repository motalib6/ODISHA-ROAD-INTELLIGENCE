"""Base MongoDB repository with safe CRUD, UTC timestamps, ObjectId normalization, and error handling."""

from datetime import datetime, timezone
from typing import Any, Callable, TypeVar

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import (
    ConnectionFailure,
    DuplicateKeyError,
    PyMongoError,
    ServerSelectionTimeoutError,
)

from app.core.exceptions import (
    AppException,
    ConflictException,
    DatabaseUnavailableException,
)
from app.core.logging import get_logger

logger = get_logger(__name__)

T = TypeVar("T")


def utc_now() -> datetime:
    """Return the current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def normalize_object_id(value: str | ObjectId) -> str | ObjectId:
    """Convert a 24-char hex string into a BSON ObjectId when valid."""
    if isinstance(value, ObjectId):
        return value
    if isinstance(value, str) and ObjectId.is_valid(value):
        return ObjectId(value)
    return value


def normalize_document(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    """Normalize a MongoDB document so `_id` is stringified and `id` is populated."""
    if doc is None:
        return None
    normalized = dict(doc)
    if "_id" in normalized:
        str_id = str(normalized["_id"])
        normalized["_id"] = str_id
        normalized.setdefault("id", str_id)
    return normalized


class BaseRepository:
    """Generic PyMongo collection wrapper with consistent error handling and UTC timestamps."""

    collection_name: str = ""

    def __init__(
        self,
        db_or_collection: Database | Collection,
        collection_name: str | None = None,
    ) -> None:
        resolved_name = collection_name or self.collection_name
        if isinstance(db_or_collection, Collection) or (
            resolved_name == "" and hasattr(db_or_collection, "find_one")
        ):
            self.collection: Collection = db_or_collection  # type: ignore[assignment]
            self.collection_name = getattr(self.collection, "name", resolved_name)
        else:
            if not resolved_name:
                raise ValueError("collection_name must be provided when initializing with a Database")
            self.collection_name = resolved_name
            self.collection = db_or_collection[resolved_name]  # type: ignore[index]

    def _run(self, operation_name: str, fn: Callable[[], T]) -> T:
        """Execute a PyMongo operation and translate driver errors into AppExceptions."""
        try:
            return fn()
        except DuplicateKeyError as exc:
            logger.warning(
                "DuplicateKeyError during %s on collection '%s'",
                operation_name,
                self.collection_name,
            )
            raise ConflictException(
                message=f"Duplicate record in '{self.collection_name}'",
                details={"collection": self.collection_name, "operation": operation_name},
            ) from exc
        except (ConnectionFailure, ServerSelectionTimeoutError) as exc:
            logger.error(
                "Database connection failure during %s on collection '%s': %s",
                operation_name,
                self.collection_name,
                type(exc).__name__,
            )
            raise DatabaseUnavailableException(
                message="Database service is temporarily unavailable",
                details={"collection": self.collection_name, "operation": operation_name},
            ) from exc
        except PyMongoError as exc:
            logger.error(
                "PyMongoError during %s on collection '%s': %s",
                operation_name,
                self.collection_name,
                type(exc).__name__,
            )
            raise AppException(
                message=f"Database operation '{operation_name}' failed",
                status_code=500,
                error_code="DATABASE_ERROR",
                details={"collection": self.collection_name, "operation": operation_name},
            ) from exc

    def find_by_id(
        self,
        doc_id: str | ObjectId,
        projection: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """Fetch a single document by its `_id` (ObjectId or string)."""
        oid = normalize_object_id(doc_id)

        def _op() -> dict[str, Any] | None:
            doc = self.collection.find_one({"_id": oid}, projection)
            if doc is None and isinstance(doc_id, str) and isinstance(oid, ObjectId):
                doc = self.collection.find_one({"_id": doc_id}, projection)
            return normalize_document(doc)

        return self._run("find_by_id", _op)

    def find_one(
        self,
        query: dict[str, Any],
        projection: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """Fetch a single document matching `query`."""
        return self._run(
            "find_one",
            lambda: normalize_document(self.collection.find_one(query, projection)),
        )

    def find_many(
        self,
        query: dict[str, Any] | None = None,
        sort: list[tuple[str, int]] | None = None,
        skip: int = 0,
        limit: int = 100,
        projection: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Fetch multiple documents with optional sorting, pagination, and projection."""
        filter_query = query or {}
        safe_skip = max(0, skip)
        safe_limit = max(1, min(limit, 500)) if limit > 0 else 0

        def _op() -> list[dict[str, Any]]:
            cursor = self.collection.find(filter_query, projection)
            if sort:
                cursor = cursor.sort(sort)
            if safe_skip:
                cursor = cursor.skip(safe_skip)
            if safe_limit:
                cursor = cursor.limit(safe_limit)
            return [
                norm
                for doc in cursor
                if (norm := normalize_document(doc)) is not None
            ]

        return self._run("find_many", _op)

    def insert_one(self, document: dict[str, Any]) -> dict[str, Any]:
        """Insert a document with automatic UTC `created_at` and `updated_at` timestamps."""
        now = utc_now()
        doc = dict(document)
        doc.setdefault("created_at", now)
        doc.setdefault("updated_at", now)

        def _op() -> dict[str, Any]:
            result = self.collection.insert_one(doc)
            doc["_id"] = result.inserted_id
            normalized = normalize_document(doc)
            assert normalized is not None
            return normalized

        return self._run("insert_one", _op)

    def update_one(
        self,
        query: dict[str, Any],
        update: dict[str, Any],
        upsert: bool = False,
        return_after: bool = True,
    ) -> dict[str, Any] | None:
        """Update a single document with automatic UTC `updated_at` timestamp."""
        now = utc_now()
        has_operators = any(k.startswith("$") for k in update)
        if has_operators:
            update_doc: dict[str, Any] = {k: (dict(v) if isinstance(v, dict) else v) for k, v in update.items()}
            set_fields = dict(update_doc.get("$set", {}))
            set_fields["updated_at"] = now
            update_doc["$set"] = set_fields
            if upsert:
                set_on_insert = dict(update_doc.get("$setOnInsert", {}))
                set_on_insert.setdefault("created_at", now)
                update_doc["$setOnInsert"] = set_on_insert
        else:
            set_fields = dict(update)
            set_fields["updated_at"] = now
            update_doc = {"$set": set_fields}
            if upsert:
                update_doc["$setOnInsert"] = {"created_at": now}

        return_doc = ReturnDocument.AFTER if return_after else ReturnDocument.BEFORE

        def _op() -> dict[str, Any] | None:
            doc = self.collection.find_one_and_update(
                query,
                update_doc,
                upsert=upsert,
                return_document=return_doc,
            )
            return normalize_document(doc)

        return self._run("update_one", _op)

    def count(self, query: dict[str, Any] | None = None) -> int:
        """Return the number of documents matching `query`."""
        filter_query = query or {}
        return self._run("count", lambda: int(self.collection.count_documents(filter_query)))

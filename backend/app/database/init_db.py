"""Non-destructive MongoDB initialization script and CLI entrypoint."""

import argparse
import json
from typing import Any

from pymongo.database import Database
from pymongo.errors import CollectionInvalid, ConnectionFailure, OperationFailure, PyMongoError, ServerSelectionTimeoutError

from app.core.exceptions import DatabaseUnavailableException
from app.core.logging import get_logger, setup_logging
from app.database.mongodb import close_client, ensure_indexes, get_database
from app.database.schemas import COLLECTION_VALIDATORS, TARGET_COLLECTIONS

logger = get_logger(__name__)


def _is_mongomock_database(database: Database) -> bool:
    """Return True when the database instance is backed by mongomock."""
    return type(database.client).__module__.startswith("mongomock")


def init_database(
    db: Database | None = None,
    *,
    apply_validators: bool = True,
) -> dict[str, Any]:
    """Initialize all 10 collections, apply BSON validators safely, and ensure indexes.

    This operation is strictly non-destructive: existing collections and documents
    are never dropped, replaced, or deleted.
    """
    try:
        database = db if db is not None else get_database()
        existing = set(database.list_collection_names())
        created: list[str] = []
        validators_applied: list[str] = []
        validators_skipped: list[str] = []
        is_mock = _is_mongomock_database(database)

        for name in TARGET_COLLECTIONS:
            if name not in existing:
                try:
                    database.create_collection(name)
                    created.append(name)
                    existing.add(name)
                except CollectionInvalid:
                    # Collection may have been created concurrently.
                    existing.add(name)

            validator = COLLECTION_VALIDATORS.get(name)
            if not apply_validators or validator is None:
                validators_skipped.append(name)
                continue

            if is_mock:
                validators_skipped.append(name)
                continue

            try:
                database.command(
                    {
                        "collMod": name,
                        "validator": validator,
                        "validationLevel": "moderate",
                        "validationAction": "error",
                    }
                )
                validators_applied.append(name)
            except (NotImplementedError, OperationFailure) as exc:
                logger.info(
                    "Skipping collMod validator for '%s' (%s)",
                    name,
                    type(exc).__name__,
                )
                validators_skipped.append(name)

        ensure_indexes(database)

        summary: dict[str, Any] = {
            "database": database.name,
            "collections_total": len(TARGET_COLLECTIONS),
            "collections_created": created,
            "validators_applied": validators_applied,
            "validators_skipped": validators_skipped,
            "indexes_ensured": True,
        }
        logger.info(
            "Database '%s' initialized (created=%d, validators_applied=%d, validators_skipped=%d)",
            database.name,
            len(created),
            len(validators_applied),
            len(validators_skipped),
        )
        return summary
    except DatabaseUnavailableException:
        raise
    except (ConnectionFailure, ServerSelectionTimeoutError) as exc:
        logger.error("MongoDB unavailable during init_database (%s)", type(exc).__name__)
        raise DatabaseUnavailableException(
            "Database unavailable during initialization"
        ) from exc
    except PyMongoError as exc:
        logger.error("MongoDB error during init_database (%s)", type(exc).__name__)
        raise DatabaseUnavailableException(
            "Failed to initialize MongoDB collections"
        ) from exc


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for `python -m app.database.init_db`."""
    parser = argparse.ArgumentParser(
        description="Non-destructively initialize Odisha Road Intelligence MongoDB collections, validators, and indexes."
    )
    parser.add_argument(
        "--no-validators",
        action="store_true",
        help="Skip applying BSON $jsonSchema validators via collMod.",
    )
    args = parser.parse_args(argv)

    setup_logging()
    try:
        db = get_database()
        summary = init_database(db, apply_validators=not args.no_validators)
        print(json.dumps(summary, indent=2))
        return 0
    finally:
        close_client()


if __name__ == "__main__":
    raise SystemExit(main())

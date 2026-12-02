"""Pytest configuration and shared fixtures using mongomock and FastAPI TestClient."""

import os
from collections.abc import Generator

# Set deterministic test environment variables before importing app modules.
os.environ["ENVIRONMENT"] = "test"
os.environ["JWT_SECRET_KEY"] = "test-jwt-secret-key-odisha-road-intelligence"
os.environ["MONGODB_URI"] = "mongodb://localhost:27017"
os.environ["MONGODB_DB_NAME"] = "odisha_road_intelligence_test"
os.environ["SEED_DEMO_DATA"] = "false"

import mongomock
import pytest
from fastapi.testclient import TestClient
from pymongo.database import Database

from app.database import mongodb
from app.database.mongodb import ensure_indexes, get_db
from app.database.seed import seed_demo_data
from app.main import app


@pytest.fixture()
def mock_db(monkeypatch: pytest.MonkeyPatch) -> Generator[Database, None, None]:
    """Provide an isolated mongomock database seeded with DEMO users and telemetry."""
    mongo_client = mongomock.MongoClient()
    db = mongo_client["odisha_road_intelligence_test"]

    # Ensure any direct get_database() calls (including app lifespan) use mongomock.
    monkeypatch.setattr(mongodb, "get_client", lambda: mongo_client)
    monkeypatch.setattr(mongodb, "get_database", lambda: db)

    ensure_indexes(db)
    seed_demo_data(db)

    yield db
    mongo_client.close()


@pytest.fixture()
def client(mock_db: Database) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient with get_db overridden to use mock_db."""

    def _override_get_db() -> Generator[Database, None, None]:
        yield mock_db

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def admin_headers(client: TestClient) -> dict[str, str]:
    """Authenticate as the seeded DEMO admin user and return Authorization headers."""
    response = client.post(
        "/api/v1/auth/admin/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def operator_headers(client: TestClient) -> dict[str, str]:
    """Authenticate as the seeded DEMO operator user and return Authorization headers."""
    response = client.post(
        "/api/v1/auth/operator/login",
        json={"username": "operator", "password": "operator123"},
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

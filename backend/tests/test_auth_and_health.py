"""Tests for health check, authentication, and RBAC enforcement."""

from fastapi.testclient import TestClient


def test_health_check(client: TestClient) -> None:
    """GET /api/v1/health should report ok status and connected database."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
    assert "version" in data
    assert "timestamp" in data


def test_root_endpoint(client: TestClient) -> None:
    """GET / should return service metadata and docs pointer."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["docs"] == "/docs"
    assert data["api_prefix"] == "/api/v1"


def test_admin_and_operator_login(client: TestClient) -> None:
    """Admin and operator logins should succeed on their respective endpoints and /login."""
    admin_resp = client.post(
        "/api/v1/auth/admin/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert admin_resp.status_code == 200
    admin_data = admin_resp.json()
    assert admin_data["token_type"] == "bearer"
    assert admin_data["user"]["role"] == "admin"

    op_resp = client.post(
        "/api/v1/auth/operator/login",
        json={"username": "operator", "password": "operator123"},
    )
    assert op_resp.status_code == 200
    op_data = op_resp.json()
    assert op_data["user"]["role"] == "operator"

    generic_resp = client.post(
        "/api/v1/auth/login",
        json={"username": "operator", "password": "operator123"},
    )
    assert generic_resp.status_code == 200


def test_login_role_mismatch_and_bad_password(client: TestClient) -> None:
    """Wrong password returns 401; operator on /admin/login returns 403."""
    bad_pw = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "wrong-password"},
    )
    assert bad_pw.status_code == 401

    wrong_portal = client.post(
        "/api/v1/auth/admin/login",
        json={"username": "operator", "password": "operator123"},
    )
    assert wrong_portal.status_code == 403


def test_auth_me_and_rbac_enforcement(
    client: TestClient,
    admin_headers: dict[str, str],
    operator_headers: dict[str, str],
) -> None:
    """Unauthenticated requests get 401; operator on admin-only routes gets 403."""
    unauth_me = client.get("/api/v1/auth/me")
    assert unauth_me.status_code == 401

    op_me = client.get("/api/v1/auth/me", headers=operator_headers)
    assert op_me.status_code == 200
    assert op_me.json()["username"] == "operator"

    new_user_payload = {
        "username": "operator2",
        "full_name": "Subham P.",
        "email": "operator2@odisharoad.demo",
        "password": "password123",
        "role": "operator",
    }
    op_create = client.post(
        "/api/v1/auth/users",
        json=new_user_payload,
        headers=operator_headers,
    )
    assert op_create.status_code == 403

    admin_create = client.post(
        "/api/v1/auth/users",
        json=new_user_payload,
        headers=admin_headers,
    )
    assert admin_create.status_code == 201
    assert admin_create.json()["username"] == "operator2"
    assert "hashed_password" not in admin_create.json()

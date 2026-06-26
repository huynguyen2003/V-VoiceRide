from __future__ import annotations

from datetime import timedelta
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient
from sqlalchemy import select

import auth.routes as auth_routes
from app import app
from auth.security import utc_now
from database.models import AuthSession, User
from database.session import get_session_factory
from conftest import create_user


def test_register_verify_login_logout_and_duplicate_email(monkeypatch) -> None:
    sent: list[tuple[str, str]] = []
    monkeypatch.setattr(
        auth_routes,
        "send_verification_email",
        lambda email, verify_url: sent.append((email, verify_url)),
    )

    with TestClient(app) as client:
        register_response = client.post(
            "/auth/register",
            json={
                "email": "  USER@example.COM ",
                "display_name": "  Demo   User ",
                "password": "user-password",
            },
        )
        assert register_response.status_code == 201
        assert sent[0][0] == "user@example.com"

        login_before_verify = client.post(
            "/auth/login",
            json={"email": "user@example.com", "password": "user-password"},
        )
        assert login_before_verify.status_code == 403

        token = parse_qs(urlparse(sent[0][1]).query)["token"][0]
        verify_response = client.get(f"/auth/verify?token={token}", follow_redirects=False)
        assert verify_response.status_code == 303
        assert verify_response.headers["location"].endswith("/?verified=1")

        login_response = client.post(
            "/auth/login",
            json={"email": "USER@example.com", "password": "user-password"},
        )
        assert login_response.status_code == 200
        assert login_response.json()["user"]["email"] == "user@example.com"
        assert login_response.json()["user"]["role"] == "user"
        assert "vvr_session" in login_response.cookies

        duplicate_response = client.post(
            "/auth/register",
            json={
                "email": "user@example.com",
                "display_name": "Duplicate",
                "password": "user-password",
            },
        )
        assert duplicate_response.status_code == 409

        csrf_token = login_response.json()["csrf_token"]
        logout_response = client.post("/auth/logout", headers={"X-CSRF-Token": csrf_token})
        assert logout_response.status_code == 200
        assert client.get("/auth/me").status_code == 401


def test_verify_redirects_to_login_with_error_for_invalid_token() -> None:
    with TestClient(app) as client:
        response = client.get("/auth/verify?token=missing-token", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"].endswith("/?verify_error=invalid")


def test_verification_email_uses_public_app_url(monkeypatch) -> None:
    sent: list[str] = []
    monkeypatch.setenv("PUBLIC_APP_URL", "https://demo.example.com/base-ignored")
    monkeypatch.setattr(
        auth_routes,
        "send_verification_email",
        lambda _email, verify_url: sent.append(verify_url),
    )

    with TestClient(app) as client:
        response = client.post(
            "/auth/register",
            json={
                "email": "public-url@example.com",
                "display_name": "Public Url",
                "password": "user-password",
            },
        )

    assert response.status_code == 201
    assert sent
    parsed = urlparse(sent[0])
    assert parsed.scheme == "https"
    assert parsed.netloc == "demo.example.com"
    assert parsed.path == "/auth/verify"
    assert "token" in parse_qs(parsed.query)


def test_login_wrong_password_expired_session_and_unknown_token() -> None:
    create_user("user@example.com", "User Demo", "user-password")

    with TestClient(app) as client:
        wrong_password = client.post(
            "/auth/login",
            json={"email": "user@example.com", "password": "wrong-password"},
        )
        assert wrong_password.status_code == 401

        login_response = client.post(
            "/auth/login",
            json={"email": "user@example.com", "password": "user-password"},
        )
        assert login_response.status_code == 200
        assert client.get("/auth/me").status_code == 200

        db = get_session_factory()()
        try:
            auth_session = db.scalar(select(AuthSession))
            assert auth_session is not None
            auth_session.expires_at = utc_now() - timedelta(minutes=1)
            db.commit()
        finally:
            db.close()
        assert client.get("/auth/me").status_code == 401

    with TestClient(app) as client:
        client.cookies.set("vvr_session", "missing-token")
        assert client.get("/auth/me").status_code == 401


def test_rbac_and_disabled_user_session_blocked(admin_client, user_client) -> None:
    assert user_client.get("/admin/users").status_code == 403
    assert admin_client.post(
        "/conversation/chat",
        json={"session_id": "admin-session", "message": "Đặt xe"},
    ).status_code == 403

    db = get_session_factory()()
    try:
        user = db.scalar(select(User).where(User.email == "user@example.com"))
        assert user is not None
        user.disabled_at = utc_now()
        db.commit()
    finally:
        db.close()

    assert user_client.get("/auth/me").status_code == 403


def test_html_routes_redirect_by_auth_state(admin_client, user_client) -> None:
    assert user_client.get("/", follow_redirects=False).headers["location"] == "/app"
    assert user_client.get("/admin", follow_redirects=False).headers["location"] == "/app"
    assert admin_client.get("/", follow_redirects=False).headers["location"] == "/admin"
    assert admin_client.get("/app", follow_redirects=False).headers["location"] == "/admin"

    with TestClient(app) as anonymous:
        assert anonymous.get("/app", follow_redirects=False).headers["location"] == "/"
        assert anonymous.get("/admin", follow_redirects=False).headers["location"] == "/"


def test_csrf_required_for_protected_mutation(user_client) -> None:
    user_client.headers.pop("X-CSRF-Token", None)
    response = user_client.post(
        "/conversation/chat",
        json={"session_id": "session-1", "message": "Đặt xe"},
    )
    assert response.status_code == 403

from __future__ import annotations

import os
import tempfile
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault(
    "DATABASE_URL",
    f"sqlite:///{(Path(tempfile.gettempdir()) / 'vvr_test.db').as_posix()}",
)
os.environ.setdefault("ADMIN_USERS_JSON", "")
os.environ.setdefault("SMTP_HOST", "")
os.environ.setdefault("AUTH_COOKIE_SECURE", "false")
os.environ.setdefault("RATE_LIMIT_MAX_ATTEMPTS", "1000")

from app import app  # noqa: E402
from auth.security import hash_password  # noqa: E402
from database.base import Base  # noqa: E402
from database.models import User, UserRole, utc_now  # noqa: E402
from database.session import get_engine, get_session_factory, reset_database_engine  # noqa: E402
import database.models  # noqa: F401, E402


reset_database_engine(os.environ["DATABASE_URL"])


@pytest.fixture(autouse=True)
def clean_database() -> Generator[None, None, None]:
    engine = get_engine()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def user_client() -> Generator[TestClient, None, None]:
    create_user("user@example.com", "User Demo", "user-password", UserRole.USER.value)
    with TestClient(app) as client:
        login_response = client.post(
            "/auth/login",
            json={"email": "user@example.com", "password": "user-password"},
        )
        assert login_response.status_code == 200
        client.headers.update({"X-CSRF-Token": login_response.json()["csrf_token"]})
        yield client


@pytest.fixture
def admin_client() -> Generator[TestClient, None, None]:
    create_user("admin@example.com", "Admin Demo", "admin-password", UserRole.ADMIN.value)
    with TestClient(app) as client:
        login_response = client.post(
            "/auth/login",
            json={"email": "admin@example.com", "password": "admin-password"},
        )
        assert login_response.status_code == 200
        client.headers.update({"X-CSRF-Token": login_response.json()["csrf_token"]})
        yield client


def create_user(
    email: str,
    display_name: str,
    password: str,
    role: str = UserRole.USER.value,
    *,
    verified: bool = True,
    disabled: bool = False,
) -> User:
    db = get_session_factory()()
    try:
        user = User(
            email=email.strip().lower(),
            display_name=display_name,
            password_hash=hash_password(password),
            role=role,
            email_verified_at=utc_now() if verified else None,
            disabled_at=utc_now() if disabled else None,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    finally:
        db.close()


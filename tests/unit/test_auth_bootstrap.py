from __future__ import annotations

import json

import pytest
from sqlalchemy import func, select

from auth.bootstrap import AdminBootstrapError, bootstrap_admin_users
from database.models import User, UserRole
from database.session import get_session_factory
from conftest import create_user


def test_admin_bootstrap_is_idempotent(monkeypatch) -> None:
    monkeypatch.setenv(
        "ADMIN_USERS_JSON",
        json.dumps(
            [
                {
                    "email": "admin@example.com",
                    "display_name": "Admin One",
                    "password": "admin-password",
                }
            ]
        ),
    )

    bootstrap_admin_users()
    bootstrap_admin_users()

    db = get_session_factory()()
    try:
        count = db.scalar(select(func.count()).select_from(User))
        admin = db.scalar(select(User).where(User.email == "admin@example.com"))
        assert count == 1
        assert admin is not None
        assert admin.role == UserRole.ADMIN.value
        assert admin.email_verified_at is not None
    finally:
        db.close()


def test_admin_bootstrap_fails_when_email_belongs_to_user(monkeypatch) -> None:
    create_user("admin@example.com", "Regular User", "user-password", UserRole.USER.value)
    monkeypatch.setenv(
        "ADMIN_USERS_JSON",
        json.dumps(
            [
                {
                    "email": "admin@example.com",
                    "display_name": "Admin One",
                    "password": "admin-password",
                }
            ]
        ),
    )

    with pytest.raises(AdminBootstrapError):
        bootstrap_admin_users()


def test_admin_bootstrap_rejects_invalid_json(monkeypatch) -> None:
    monkeypatch.setenv("ADMIN_USERS_JSON", "not-json")

    with pytest.raises(AdminBootstrapError):
        bootstrap_admin_users()


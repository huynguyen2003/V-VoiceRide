from __future__ import annotations

import json
import logging
import os
from typing import Any

from sqlalchemy import select

from database.models import User, UserRole, utc_now
from database.session import get_session_factory
from .security import hash_password, normalize_email

logger = logging.getLogger(__name__)


class AdminBootstrapError(RuntimeError):
    """Raised when ADMIN_USERS_JSON is invalid or conflicts with an existing user."""


def bootstrap_admin_users() -> None:
    raw_admins = os.getenv("ADMIN_USERS_JSON", "").strip()
    if not raw_admins:
        logger.info("ADMIN_USERS_JSON is empty; no admin bootstrap performed.")
        return

    admin_specs = _parse_admin_users(raw_admins)
    if not admin_specs:
        return

    db = get_session_factory()()
    try:
        for spec in admin_specs:
            email = normalize_email(str(spec["email"]))
            existing = db.scalar(select(User).where(User.email == email))
            if existing is not None:
                if existing.role != UserRole.ADMIN.value:
                    raise AdminBootstrapError(
                        f"ADMIN_USERS_JSON email {email} already belongs to a non-admin user."
                    )
                continue

            db.add(
                User(
                    email=email,
                    display_name=str(spec["display_name"]).strip(),
                    password_hash=hash_password(str(spec["password"])),
                    role=UserRole.ADMIN.value,
                    email_verified_at=utc_now(),
                )
            )
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Admin bootstrap failed.")
        raise
    finally:
        db.close()


def _parse_admin_users(raw_admins: str) -> list[dict[str, str]]:
    try:
        data = json.loads(raw_admins)
    except json.JSONDecodeError as exc:
        raise AdminBootstrapError("ADMIN_USERS_JSON must be a JSON array.") from exc

    if not isinstance(data, list):
        raise AdminBootstrapError("ADMIN_USERS_JSON must be a JSON array.")

    specs: list[dict[str, str]] = []
    seen_emails: set[str] = set()
    for index, item in enumerate(data):
        if not isinstance(item, dict):
            raise AdminBootstrapError(f"Admin spec at index {index} must be an object.")
        spec = _validate_admin_spec(item, index)
        email = normalize_email(spec["email"])
        if email in seen_emails:
            raise AdminBootstrapError(f"Duplicate admin email in ADMIN_USERS_JSON: {email}")
        seen_emails.add(email)
        specs.append(spec)
    return specs


def _validate_admin_spec(item: dict[str, Any], index: int) -> dict[str, str]:
    required_fields = ("email", "display_name", "password")
    missing = [field for field in required_fields if not str(item.get(field, "")).strip()]
    if missing:
        raise AdminBootstrapError(
            f"Admin spec at index {index} is missing fields: {', '.join(missing)}"
        )
    password = str(item["password"])
    if not 8 <= len(password) <= 128:
        raise AdminBootstrapError(
            f"Admin spec at index {index} password must be between 8 and 128 characters."
        )
    return {
        "email": str(item["email"]),
        "display_name": " ".join(str(item["display_name"]).strip().split()),
        "password": password,
    }


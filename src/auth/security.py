from __future__ import annotations

import hashlib
import os
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import Response
from pwdlib import PasswordHash

SESSION_COOKIE_NAME = "vvr_session"
CSRF_HEADER_NAME = "x-csrf-token"

_password_hash = PasswordHash.recommended()


def normalize_email(email: str) -> str:
    return email.strip().lower()


def validate_password(password: str) -> None:
    if not 8 <= len(password) <= 128:
        raise ValueError("Password must be between 8 and 128 characters.")


def hash_password(password: str) -> str:
    validate_password(password)
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hash.verify(password, password_hash)
    except Exception:
        return False


def generate_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def utc_now() -> datetime:
    return datetime.now(UTC)


def is_past(value: datetime) -> bool:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value <= utc_now()


def session_ttl() -> timedelta:
    return timedelta(hours=int(os.getenv("AUTH_SESSION_TTL_HOURS", "24")))


def verification_ttl() -> timedelta:
    return timedelta(hours=int(os.getenv("EMAIL_VERIFICATION_TTL_HOURS", "24")))


def cookie_secure() -> bool:
    return os.getenv("AUTH_COOKIE_SECURE", "false").strip().lower() == "true"


def csrf_cookie_name() -> str:
    return os.getenv("AUTH_CSRF_COOKIE_NAME", "vvr_csrf")


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=int(session_ttl().total_seconds()),
        httponly=True,
        secure=cookie_secure(),
        samesite="strict",
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        secure=cookie_secure(),
        samesite="strict",
        path="/",
    )


def set_csrf_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=csrf_cookie_name(),
        value=token,
        max_age=int(session_ttl().total_seconds()),
        httponly=False,
        secure=cookie_secure(),
        samesite="strict",
        path="/",
    )


def clear_csrf_cookie(response: Response) -> None:
    response.delete_cookie(
        key=csrf_cookie_name(),
        secure=cookie_secure(),
        samesite="strict",
        path="/",
    )

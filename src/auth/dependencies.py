from __future__ import annotations

import hmac
from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import AuthSession, User, UserRole
from database.session import get_session
from .security import CSRF_HEADER_NAME, SESSION_COOKIE_NAME, hash_token, is_past, utc_now


@dataclass(frozen=True)
class AuthContext:
    user: User
    session: AuthSession


def get_auth_context(
    request: Request,
    db: Session = Depends(get_session),
) -> AuthContext:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated.")

    auth_session = db.scalar(select(AuthSession).where(AuthSession.token_hash == hash_token(token)))
    if auth_session is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated.")
    if auth_session.revoked_at is not None or is_past(auth_session.expires_at):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired.")

    user = db.get(User, auth_session.user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated.")
    if user.disabled_at is not None:
        auth_session.revoked_at = utc_now()
        db.commit()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User is disabled.")

    return AuthContext(user=user, session=auth_session)


def verify_csrf(
    request: Request,
    auth_context: AuthContext = Depends(get_auth_context),
) -> None:
    csrf_token = request.headers.get(CSRF_HEADER_NAME)
    if not csrf_token or not auth_context.session.csrf_token_hash:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid CSRF token.")
    if not hmac.compare_digest(hash_token(csrf_token), auth_context.session.csrf_token_hash):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid CSRF token.")


def require_user(auth_context: AuthContext = Depends(get_auth_context)) -> User:
    if auth_context.user.role != UserRole.USER.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User role required.")
    return auth_context.user


def require_admin(auth_context: AuthContext = Depends(get_auth_context)) -> User:
    if auth_context.user.role != UserRole.ADMIN.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required.")
    return auth_context.user


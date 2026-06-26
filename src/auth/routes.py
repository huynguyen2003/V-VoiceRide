from __future__ import annotations

import os
from urllib.parse import urlencode, urljoin

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from database.models import AuthSession, EmailVerificationToken, User, UserRole, utc_now
from database.session import get_session
from .dependencies import AuthContext, get_auth_context, verify_csrf
from .mailer import EmailDeliveryError, send_verification_email
from .rate_limit import enforce_rate_limit, rate_limit_key
from .schemas import (
    AuthResponse,
    CsrfResponse,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResendVerificationRequest,
    UserResponse,
)
from .security import (
    clear_csrf_cookie,
    clear_session_cookie,
    generate_token,
    hash_password,
    hash_token,
    is_past,
    normalize_email,
    session_ttl,
    set_csrf_cookie,
    set_session_cookie,
    utc_now as security_utc_now,
    verification_ttl,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_session),
) -> MessageResponse:
    email = normalize_email(str(payload.email))
    enforce_rate_limit(
        db,
        key=rate_limit_key(request, "register", email),
        action="register",
    )

    if db.scalar(select(User).where(User.email == email)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already exists.")

    verification_token = generate_token()
    user = User(
        email=email,
        display_name=payload.display_name,
        password_hash=hash_password(payload.password),
        role=UserRole.USER.value,
    )
    db.add(user)
    db.flush()
    db.add(
        EmailVerificationToken(
            token_hash=hash_token(verification_token),
            user_id=user.id,
            expires_at=security_utc_now() + verification_ttl(),
        )
    )
    db.commit()

    _send_verification_or_503(request, email, verification_token)
    return MessageResponse(message="Registration successful. Please verify your email before login.")


@router.get("/verify", response_class=RedirectResponse)
def verify_email(
    token: str,
    request: Request,
    db: Session = Depends(get_session),
) -> RedirectResponse:
    enforce_rate_limit(
        db,
        key=rate_limit_key(request, "verify", token[:12]),
        action="verify",
    )
    verification = db.scalar(
        select(EmailVerificationToken).where(
            EmailVerificationToken.token_hash == hash_token(token),
        )
    )
    if verification is None or verification.consumed_at is not None:
        return _verification_redirect(request, verify_error="invalid")
    if is_past(verification.expires_at):
        return _verification_redirect(request, verify_error="expired")

    user = db.get(User, verification.user_id)
    if user is None:
        return _verification_redirect(request, verify_error="invalid")
    now = security_utc_now()
    user.email_verified_at = now
    verification.consumed_at = now
    db.commit()
    return _verification_redirect(request, verified="1")


@router.post("/resend-verification", response_model=MessageResponse)
def resend_verification(
    payload: ResendVerificationRequest,
    request: Request,
    db: Session = Depends(get_session),
) -> MessageResponse:
    email = normalize_email(str(payload.email))
    enforce_rate_limit(
        db,
        key=rate_limit_key(request, "resend_verification", email),
        action="resend_verification",
    )

    user = db.scalar(select(User).where(User.email == email))
    if user is None or user.email_verified_at is not None:
        return MessageResponse(
            message="If the account needs verification, a new verification email has been sent."
        )

    verification_token = generate_token()
    db.add(
        EmailVerificationToken(
            token_hash=hash_token(verification_token),
            user_id=user.id,
            expires_at=security_utc_now() + verification_ttl(),
        )
    )
    db.commit()
    _send_verification_or_503(request, email, verification_token)
    return MessageResponse(
        message="If the account needs verification, a new verification email has been sent."
    )


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_session),
) -> AuthResponse:
    email = normalize_email(str(payload.email))
    enforce_rate_limit(
        db,
        key=rate_limit_key(request, "login", email),
        action="login",
    )

    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    if user.email_verified_at is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Email is not verified.")
    if user.disabled_at is not None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User is disabled.")

    session_token = generate_token()
    csrf_token = generate_token()
    db.add(
        AuthSession(
            token_hash=hash_token(session_token),
            csrf_token_hash=hash_token(csrf_token),
            user_id=user.id,
            expires_at=security_utc_now() + session_ttl(),
        )
    )
    db.commit()
    set_session_cookie(response, session_token)
    set_csrf_cookie(response, csrf_token)
    return AuthResponse(user=_user_response(user), csrf_token=csrf_token)


@router.post("/logout", response_model=MessageResponse, dependencies=[Depends(verify_csrf)])
def logout(
    response: Response,
    auth_context: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_session),
) -> MessageResponse:
    auth_context.session.revoked_at = security_utc_now()
    db.commit()
    clear_session_cookie(response)
    clear_csrf_cookie(response)
    return MessageResponse(message="Logged out.")


@router.get("/me", response_model=UserResponse)
def me(auth_context: AuthContext = Depends(get_auth_context)) -> UserResponse:
    return _user_response(auth_context.user)


@router.get("/csrf", response_model=CsrfResponse)
def csrf(
    response: Response,
    auth_context: AuthContext = Depends(get_auth_context),
    db: Session = Depends(get_session),
) -> CsrfResponse:
    csrf_token = generate_token()
    auth_context.session.csrf_token_hash = hash_token(csrf_token)
    db.commit()
    set_csrf_cookie(response, csrf_token)
    return CsrfResponse(csrf_token=csrf_token)


def revoke_user_sessions(db: Session, user_id: int) -> None:
    db.execute(
        update(AuthSession)
        .where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=utc_now())
    )


def _send_verification_or_503(request: Request, email: str, token: str) -> None:
    verify_url = _verification_url(request, token)
    try:
        send_verification_email(email, verify_url)
    except EmailDeliveryError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not send verification email. Please try again later.",
        ) from exc


def _verification_url(request: Request, token: str) -> str:
    base_url = _public_app_url(request)
    return _url_with_query(urljoin(base_url, "/auth/verify"), {"token": token})


def _verification_redirect(
    request: Request,
    *,
    verified: str | None = None,
    verify_error: str | None = None,
) -> RedirectResponse:
    query: dict[str, str] = {}
    if verified is not None:
        query["verified"] = verified
    if verify_error is not None:
        query["verify_error"] = verify_error
    return RedirectResponse(_url_with_query(_public_app_url(request), query), status_code=303)


def _public_app_url(request: Request) -> str:
    configured_url = os.getenv("PUBLIC_APP_URL", "").strip()
    if configured_url:
        return configured_url.rstrip("/") + "/"
    return str(request.url_for("index"))


def _url_with_query(base_url: str, query: dict[str, str]) -> str:
    separator = "&" if "?" in base_url else "?"
    return f"{base_url}{separator}{urlencode(query)}" if query else base_url


def _user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        email_verified_at=user.email_verified_at,
        disabled_at=user.disabled_at,
        created_at=user.created_at,
    )

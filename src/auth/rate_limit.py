from __future__ import annotations

import os
from datetime import timedelta

from fastapi import HTTPException, Request, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from database.models import RateLimitEvent
from .security import utc_now


def rate_limit_key(request: Request, action: str, identifier: str = "") -> str:
    client_host = request.client.host if request.client else "unknown"
    normalized_identifier = identifier.strip().lower()
    return f"{action}:{client_host}:{normalized_identifier}"


def enforce_rate_limit(db: Session, *, key: str, action: str) -> None:
    window_seconds = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "900"))
    max_attempts = int(os.getenv("RATE_LIMIT_MAX_ATTEMPTS", "20"))
    cutoff = utc_now() - timedelta(seconds=window_seconds)

    try:
        db.execute(delete(RateLimitEvent).where(RateLimitEvent.created_at < cutoff))
        attempt_count = db.scalar(
            select(func.count()).select_from(RateLimitEvent).where(
                RateLimitEvent.key == key,
                RateLimitEvent.action == action,
                RateLimitEvent.created_at >= cutoff,
            )
        )
        if int(attempt_count or 0) >= max_attempts:
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many attempts. Please try again later.",
            )
        db.add(RateLimitEvent(key=key, action=action))
        db.commit()
    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise


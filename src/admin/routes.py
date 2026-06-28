from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from auth.dependencies import require_admin, verify_csrf
from auth.routes import revoke_user_sessions
from database.models import AuditLog, Booking, BookingStatus, User, UserRole, utc_now
from database.session import get_session

from .schemas import (
    AdminBookingResponse,
    AdminUserResponse,
    AuditLogResponse,
    BookingStatusUpdate,
    UserDisabledUpdate,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[AdminUserResponse])
def list_users(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_session),
) -> list[AdminUserResponse]:
    users = db.scalars(select(User).order_by(desc(User.created_at))).all()
    return [_admin_user_response(user) for user in users]


@router.patch(
    "/users/{user_id}/disabled",
    response_model=AdminUserResponse,
    dependencies=[Depends(verify_csrf)],
)
def update_user_disabled(
    user_id: int,
    payload: UserDisabledUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_session),
) -> AdminUserResponse:
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if target.role != UserRole.USER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only user accounts can be disabled from admin dashboard.",
        )

    before = _admin_user_snapshot(target)
    target.disabled_at = utc_now() if payload.disabled else None
    if payload.disabled:
        revoke_user_sessions(db, target.id)
    after = _admin_user_snapshot(target)
    if before != after:
        db.add(
            AuditLog(
                actor_user_id=admin.id,
                action="user_disabled_updated",
                entity_type="user",
                entity_id=str(target.id),
                before_json=before,
                after_json=after,
            )
        )
    db.commit()
    return _admin_user_response(target)


@router.get("/bookings", response_model=list[AdminBookingResponse])
def list_bookings(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_session),
) -> list[AdminBookingResponse]:
    rows = db.execute(
        select(Booking, User)
        .join(User, Booking.owner_user_id == User.id)
        .order_by(desc(Booking.created_at))
    ).all()
    return [_admin_booking_response(booking, owner) for booking, owner in rows]


@router.patch(
    "/bookings/{booking_id}/status",
    response_model=AdminBookingResponse,
    dependencies=[Depends(verify_csrf)],
)
def update_booking_status(
    booking_id: str,
    payload: BookingStatusUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_session),
) -> AdminBookingResponse:
    booking = db.scalar(select(Booking).where(Booking.booking_id == booking_id))
    if booking is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")
    if booking.status != BookingStatus.CONFIRMED.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only confirmed bookings can be changed by admin.",
        )

    owner = db.get(User, booking.owner_user_id)
    if owner is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking owner not found.")

    before = _booking_snapshot(booking)
    booking.status = payload.status
    after = _booking_snapshot(booking)
    db.add(
        AuditLog(
            actor_user_id=admin.id,
            action="booking_status_updated",
            entity_type="booking",
            entity_id=booking.booking_id,
            before_json=before,
            after_json=after,
        )
    )
    db.commit()
    return _admin_booking_response(booking, owner)


@router.get("/audit-logs", response_model=list[AuditLogResponse])
def list_audit_logs(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_session),
) -> list[AuditLogResponse]:
    logs = db.scalars(select(AuditLog).order_by(desc(AuditLog.created_at)).limit(100)).all()
    return [
        AuditLogResponse(
            id=log.id,
            actor_user_id=log.actor_user_id,
            action=log.action,
            entity_type=log.entity_type,
            entity_id=log.entity_id,
            before_json=log.before_json,
            after_json=log.after_json,
            created_at=log.created_at,
        )
        for log in logs
    ]


def _admin_user_response(user: User) -> AdminUserResponse:
    return AdminUserResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        email_verified_at=user.email_verified_at,
        disabled_at=user.disabled_at,
        created_at=user.created_at,
    )


def _admin_user_snapshot(user: User) -> dict[str, object]:
    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "role": user.role,
        "email_verified_at": user.email_verified_at.isoformat()
        if user.email_verified_at
        else None,
        "disabled_at": user.disabled_at.isoformat() if user.disabled_at else None,
        "created_at": user.created_at.isoformat(),
    }


def _admin_booking_response(booking: Booking, owner: User) -> AdminBookingResponse:
    return AdminBookingResponse(
        booking_id=booking.booking_id,
        owner_user_id=booking.owner_user_id,
        owner_email=owner.email,
        owner_display_name=owner.display_name,
        pickup_text=booking.pickup_text,
        pickup_json=booking.pickup_json,
        destination_text=booking.destination_text,
        destination_json=booking.destination_json,
        vehicle_type=booking.vehicle_type,
        status=booking.status,
        created_at=booking.created_at,
        updated_at=booking.updated_at,
    )


def _booking_snapshot(booking: Booking) -> dict[str, object]:
    return {
        "booking_id": booking.booking_id,
        "owner_user_id": booking.owner_user_id,
        "pickup_text": booking.pickup_text,
        "destination_text": booking.destination_text,
        "vehicle_type": booking.vehicle_type,
        "status": booking.status,
    }

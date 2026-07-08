from __future__ import annotations

from sqlalchemy import select

from database.models import AuditLog, Booking, BookingStatus, UserRole
from database.session import get_session_factory
from conftest import create_user


def test_admin_lists_users_without_sensitive_fields(admin_client) -> None:
    create_user("user2@example.com", "User Two", "user-password", UserRole.USER.value)

    response = admin_client.get("/admin/users")

    assert response.status_code == 200
    users = response.json()
    assert {user["email"] for user in users} >= {"admin@example.com", "user2@example.com"}
    assert all("password_hash" not in user for user in users)
    assert all("token" not in user for user in users)


def test_admin_disables_user_and_writes_audit_log(admin_client) -> None:
    user = create_user("target@example.com", "Target User", "user-password", UserRole.USER.value)

    response = admin_client.patch(f"/admin/users/{user.id}/disabled", json={"disabled": True})

    assert response.status_code == 200
    assert response.json()["disabled_at"] is not None

    db = get_session_factory()()
    try:
        audit_log = db.scalar(select(AuditLog).where(AuditLog.action == "user_disabled_updated"))
        assert audit_log is not None
        assert audit_log.entity_type == "user"
        assert audit_log.entity_id == str(user.id)
    finally:
        db.close()


def test_admin_cannot_disable_admin(admin_client) -> None:
    response = admin_client.patch("/admin/users/1/disabled", json={"disabled": True})

    assert response.status_code == 403


def test_admin_lists_booking_without_raw_context_and_changes_status(admin_client) -> None:
    owner = create_user("booking-owner@example.com", "Booking Owner", "user-password")
    db = get_session_factory()()
    try:
        db.add(
            Booking(
                booking_id="BK-ADMIN1",
                owner_user_id=owner.id,
                pickup_text="VinUni",
                pickup_json=None,
                destination_text="Bạch Mai",
                destination_json=None,
                vehicle_type="xe 4 chỗ",
                status=BookingStatus.CONFIRMED.value,
            )
        )
        db.commit()
    finally:
        db.close()

    list_response = admin_client.get("/admin/bookings")
    assert list_response.status_code == 200
    booking = list_response.json()[0]
    assert booking["booking_id"] == "BK-ADMIN1"
    assert "context" not in booking
    assert "audio" not in booking

    patch_response = admin_client.patch(
        "/admin/bookings/BK-ADMIN1/status",
        json={"status": "completed"},
    )
    assert patch_response.status_code == 200
    assert patch_response.json()["status"] == "completed"

    conflict_response = admin_client.patch(
        "/admin/bookings/BK-ADMIN1/status",
        json={"status": "cancelled"},
    )
    assert conflict_response.status_code == 409

    db = get_session_factory()()
    try:
        audit_log = db.scalar(select(AuditLog).where(AuditLog.action == "booking_status_updated"))
        assert audit_log is not None
        assert audit_log.entity_id == "BK-ADMIN1"
    finally:
        db.close()


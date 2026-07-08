from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import func, select

import api.conversation_routes as conversation_routes
from app import app
from database.models import Booking, ConversationSession, ConversationTurn, UserRole
from database.session import get_session_factory
from schemas import ConversationReply, ConversationSlots, ConversationTurn as DialogueTurn, MockBooking
from conftest import create_user


class ContextEchoService:
    def __init__(self, seen_pickups: list[str | None]) -> None:
        self._seen_pickups = seen_pickups

    def handle_turn(self, turn: DialogueTurn) -> ConversationReply:
        context = turn.context
        assert context is not None
        self._seen_pickups.append(context.slots.pickup if isinstance(context.slots.pickup, str) else None)
        context.slots.pickup = turn.message
        context.last_assistant_message = f"saved {turn.message}"
        return ConversationReply(
            session_id=turn.session_id,
            assistant_message=context.last_assistant_message,
            context=context,
            missing_fields=[],
            reply_type="test_reply",
            tts_text=context.last_assistant_message,
        )


class ConfirmedBookingService:
    def handle_turn(self, turn: DialogueTurn) -> ConversationReply:
        booking = MockBooking(
            booking_id="BK-PERSIST1",
            pickup="VinUni",
            destination="Bạch Mai",
            vehicle_type="xe 4 chỗ",
        )
        context = turn.context
        assert context is not None
        context.slots = ConversationSlots(
            pickup=booking.pickup,
            destination=booking.destination,
            vehicle_type=booking.vehicle_type,
        )
        context.confirmed = True
        context.booking = booking
        context.last_assistant_message = "Booking created"
        return ConversationReply(
            session_id=turn.session_id,
            assistant_message=context.last_assistant_message,
            context=context,
            missing_fields=[],
            reply_type="booking_confirmed",
            confirmed=True,
            ready_for_confirmation=True,
        )


def test_same_client_session_id_is_isolated_between_users(monkeypatch) -> None:
    seen_pickups: list[str | None] = []
    service = ContextEchoService(seen_pickups)
    monkeypatch.setattr(conversation_routes, "create_booking_dialogue_service", lambda: service)
    monkeypatch.setenv("TTS_ENABLED", "false")

    create_user("one@example.com", "User One", "user-password", UserRole.USER.value)
    create_user("two@example.com", "User Two", "user-password", UserRole.USER.value)

    with TestClient(app) as first_client, TestClient(app) as second_client:
        first_login = first_client.post(
            "/auth/login",
            json={"email": "one@example.com", "password": "user-password"},
        )
        second_login = second_client.post(
            "/auth/login",
            json={"email": "two@example.com", "password": "user-password"},
        )
        first_client.headers.update({"X-CSRF-Token": first_login.json()["csrf_token"]})
        second_client.headers.update({"X-CSRF-Token": second_login.json()["csrf_token"]})

        assert first_client.post(
            "/conversation/chat",
            json={"session_id": "shared-session", "message": "first pickup"},
        ).status_code == 200
        assert first_client.post(
            "/conversation/chat",
            json={"session_id": "shared-session", "message": "first updated"},
        ).status_code == 200
        assert second_client.post(
            "/conversation/chat",
            json={"session_id": "shared-session", "message": "second pickup"},
        ).status_code == 200

    assert seen_pickups == [None, "first pickup", None]


def test_client_cannot_submit_context_as_source_of_truth(user_client) -> None:
    response = user_client.post(
        "/conversation/chat",
        json={
            "session_id": "session-1",
            "message": "Đặt xe",
            "context": {
                "confirmed": True,
                "booking": {"booking_id": "BK-FAKE"},
            },
        },
    )

    assert response.status_code == 422


def test_booking_persists_once_after_confirmation(monkeypatch, user_client) -> None:
    monkeypatch.setattr(
        conversation_routes,
        "create_booking_dialogue_service",
        lambda: ConfirmedBookingService(),
    )
    monkeypatch.setenv("TTS_ENABLED", "false")

    first = user_client.post(
        "/conversation/chat",
        json={"session_id": "booking-session", "message": "xác nhận đặt xe"},
    )
    second = user_client.post(
        "/conversation/chat",
        json={"session_id": "booking-session", "message": "xác nhận đặt xe"},
    )

    assert first.status_code == 200
    assert second.status_code == 200

    db = get_session_factory()()
    try:
        booking_count = db.scalar(select(func.count()).select_from(Booking))
        session_count = db.scalar(select(func.count()).select_from(ConversationSession))
        turn_count = db.scalar(select(func.count()).select_from(ConversationTurn))
        assert booking_count == 1
        assert session_count == 1
        assert turn_count == 4
    finally:
        db.close()


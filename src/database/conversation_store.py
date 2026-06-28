from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from schemas import ConversationContext, ConversationReply, MockBooking

from .models import (
    Booking,
    BookingStatus,
    ConversationSession,
    ConversationTurn,
    ConversationTurnRole,
)
from .serialization import (
    context_from_json,
    context_to_json,
    location_display,
    location_to_storage,
)


class ConversationPersistenceError(RuntimeError):
    """Raised when conversation persistence would violate ownership or uniqueness."""


class ConversationStore:
    def __init__(self, db: Session) -> None:
        self._db = db

    def load_context(self, user_id: int, client_session_id: str) -> ConversationContext:
        session = self._get_conversation_session(user_id, client_session_id)
        if session is None:
            return ConversationContext(session_id=client_session_id)
        return context_from_json(session.context_json, client_session_id)

    def list_sessions(self, user_id: int) -> list[ConversationSession]:
        return list(
            self._db.scalars(
                select(ConversationSession)
                .where(ConversationSession.user_id == user_id)
                .order_by(ConversationSession.updated_at.desc(), ConversationSession.id.desc())
            )
        )

    def list_turns(self, user_id: int, client_session_id: str) -> list[ConversationTurn]:
        session = self._get_conversation_session(user_id, client_session_id)
        if session is None:
            return []
        return list(
            self._db.scalars(
                select(ConversationTurn)
                .where(
                    ConversationTurn.user_id == user_id,
                    ConversationTurn.conversation_session_id == session.id,
                )
                .order_by(ConversationTurn.created_at.asc(), ConversationTurn.id.asc())
            )
        )

    def save_reply(
        self,
        *,
        user_id: int,
        client_session_id: str,
        user_text: str,
        reply: ConversationReply,
    ) -> None:
        try:
            conversation_session = self._get_or_create_conversation_session(
                user_id,
                client_session_id,
            )
            conversation_session.context_json = context_to_json(reply.context)
            self._db.add(
                ConversationTurn(
                    user_id=user_id,
                    conversation_session_id=conversation_session.id,
                    role=ConversationTurnRole.USER.value,
                    text=user_text,
                    reply_type=None,
                )
            )
            self._db.add(
                ConversationTurn(
                    user_id=user_id,
                    conversation_session_id=conversation_session.id,
                    role=ConversationTurnRole.ASSISTANT.value,
                    text=reply.assistant_message,
                    reply_type=reply.reply_type,
                )
            )
            if reply.context.confirmed and reply.context.booking:
                self._persist_booking(user_id, reply.context.booking)
            self._db.commit()
        except Exception:
            self._db.rollback()
            raise

    def _get_conversation_session(
        self,
        user_id: int,
        client_session_id: str,
    ) -> ConversationSession | None:
        return self._db.scalar(
            select(ConversationSession).where(
                ConversationSession.user_id == user_id,
                ConversationSession.client_session_id == client_session_id,
            )
        )

    def _get_or_create_conversation_session(
        self,
        user_id: int,
        client_session_id: str,
    ) -> ConversationSession:
        session = self._get_conversation_session(user_id, client_session_id)
        if session is not None:
            return session
        session = ConversationSession(
            user_id=user_id,
            client_session_id=client_session_id,
            context_json=context_to_json(ConversationContext(session_id=client_session_id)),
        )
        self._db.add(session)
        self._db.flush()
        return session

    def _persist_booking(self, user_id: int, booking: MockBooking) -> None:
        existing = self._db.scalar(select(Booking).where(Booking.booking_id == booking.booking_id))
        if existing is not None:
            if existing.owner_user_id != user_id:
                raise ConversationPersistenceError("Booking id belongs to another user.")
            return

        self._db.add(
            Booking(
                booking_id=booking.booking_id,
                owner_user_id=user_id,
                pickup_json=location_to_storage(booking.pickup),
                pickup_text=location_display(booking.pickup),
                destination_json=location_to_storage(booking.destination),
                destination_text=location_display(booking.destination),
                vehicle_type=booking.vehicle_type,
                status=BookingStatus.CONFIRMED.value,
            )
        )


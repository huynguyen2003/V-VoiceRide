from __future__ import annotations

from time import perf_counter

from core import record_metric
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
        started_at = perf_counter()
        session = self._get_conversation_session(user_id, client_session_id)
        if session is None:
            record_metric(
                "db_context_load_completed",
                module="db",
                user_id=user_id,
                session_id=client_session_id,
                context_load_ms=_elapsed_ms(started_at),
                context_found=False,
            )
            return ConversationContext(session_id=client_session_id)
        record_metric(
            "db_context_load_completed",
            module="db",
            user_id=user_id,
            session_id=client_session_id,
            context_load_ms=_elapsed_ms(started_at),
            context_found=True,
        )
        return context_from_json(session.context_json, client_session_id)

    def list_sessions(self, user_id: int) -> list[ConversationSession]:
        started_at = perf_counter()
        sessions = list(
        return list(
            self._db.scalars(
                select(ConversationSession)
                .where(ConversationSession.user_id == user_id)
                .order_by(ConversationSession.updated_at.desc(), ConversationSession.id.desc())
            )
        )
        record_metric(
            "db_session_lookup_completed",
            module="db",
            user_id=user_id,
            session_lookup_ms=_elapsed_ms(started_at),
            session_count=len(sessions),
        )
        return sessions

    def list_turns(self, user_id: int, client_session_id: str) -> list[ConversationTurn]:
        started_at = perf_counter()
        session = self._get_conversation_session(user_id, client_session_id)
        if session is None:
            record_metric(
                "db_turn_lookup_completed",
                module="db",
                user_id=user_id,
                session_id=client_session_id,
                turn_lookup_ms=_elapsed_ms(started_at),
                turn_count=0,
            )
            return []
        turns = list(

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
        record_metric(
            "db_turn_lookup_completed",
            module="db",
            user_id=user_id,
            session_id=client_session_id,
            turn_lookup_ms=_elapsed_ms(started_at),
            turn_count=len(turns),
        )
        return turns

    def save_reply(
        self,
        *,
        user_id: int,
        client_session_id: str,
        user_text: str,
        reply: ConversationReply,
    ) -> None:
        started_at = perf_counter()
        session_started_at = started_at
        session_lookup_ms = 0
        context_save_ms = 0
        turn_save_ms = 0
        booking_persist_ms: int | None = None
        db_commit_ms = 0
        booking_created = False
        booking_duplicate_prevented = False
        try:
            conversation_session = self._get_or_create_conversation_session(
                user_id,
                client_session_id,
            )
            session_lookup_ms = _elapsed_ms(session_started_at)
            context_started_at = perf_counter()
            conversation_session.context_json = context_to_json(reply.context)
            context_save_ms = _elapsed_ms(context_started_at)
            turn_started_at = perf_counter()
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
            turn_save_ms = _elapsed_ms(turn_started_at)
            if reply.context.confirmed and reply.context.booking:
                booking_started_at = perf_counter()
                booking_created = self._persist_booking(user_id, reply.context.booking)
                booking_duplicate_prevented = not booking_created
                booking_persist_ms = _elapsed_ms(booking_started_at)
            commit_started_at = perf_counter()
            self._db.commit()
            db_commit_ms = _elapsed_ms(commit_started_at)
            record_metric(
                "db_persistence_completed",
                module="db",
                user_id=user_id,
                session_id=client_session_id,
                db_save_reply_ms=_elapsed_ms(started_at),
                session_lookup_ms=session_lookup_ms,
                context_save_ms=context_save_ms,
                turn_save_ms=turn_save_ms,
                booking_persist_ms=booking_persist_ms,
                db_commit_ms=db_commit_ms,
                booking_attempted=bool(reply.context.confirmed and reply.context.booking),
                booking_created=booking_created,
                booking_duplicate_prevented=booking_duplicate_prevented,
                db_error_type=None,
            )
        except Exception as exc:
            self._db.rollback()
            record_metric(
                "db_persistence_failed",
                module="db",
                user_id=user_id,
                session_id=client_session_id,
                db_save_reply_ms=_elapsed_ms(started_at),
                session_lookup_ms=session_lookup_ms,
                context_save_ms=context_save_ms,
                turn_save_ms=turn_save_ms,
                booking_persist_ms=booking_persist_ms,
                db_commit_ms=db_commit_ms,
                db_error_type=exc.__class__.__name__,
            )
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

    def _persist_booking(self, user_id: int, booking: MockBooking) -> bool:
        existing = self._db.scalar(select(Booking).where(Booking.booking_id == booking.booking_id))
        if existing is not None:
            if existing.owner_user_id != user_id:
                raise ConversationPersistenceError("Booking id belongs to another user.")
            return False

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
        return True


def _elapsed_ms(started_at: float) -> int:
    return round((perf_counter() - started_at) * 1000)


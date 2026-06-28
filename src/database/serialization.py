from __future__ import annotations

from dataclasses import asdict, is_dataclass
from enum import Enum
from typing import Any

from schemas import (
    BookingLocation,
    ConversationContext,
    ConversationSlots,
    DeferredLocationResolution,
    DialogueState,
    LocationCandidate,
    MockBooking,
    PendingLocationResolution,
)


def context_to_json(context: ConversationContext) -> dict[str, Any]:
    return _plain(asdict(context))


def context_from_json(data: dict[str, Any], fallback_session_id: str) -> ConversationContext:
    slots_data = data.get("slots") or {}
    booking_data = data.get("booking")
    pending_data = data.get("pending_location")

    return ConversationContext(
        session_id=str(data.get("session_id") or fallback_session_id),
        state=_dialogue_state(data.get("state")),
        slots=ConversationSlots(
            pickup=_location_or_text(slots_data.get("pickup")),
            destination=_location_or_text(slots_data.get("destination")),
            vehicle_type=slots_data.get("vehicle_type"),
        ),
        pending_location=_pending_location(pending_data),
        deferred_locations=[
            DeferredLocationResolution(
                field_name=str(item.get("field_name") or ""),
                original_text=str(item.get("original_text") or ""),
            )
            for item in data.get("deferred_locations") or []
            if isinstance(item, dict)
        ],
        last_assistant_message=data.get("last_assistant_message"),
        confirmed=bool(data.get("confirmed", False)),
        booking=_booking(booking_data),
        draft_revision=int(data.get("draft_revision") or 0),
        confirmation_revision=data.get("confirmation_revision"),
    )


def location_to_storage(value: BookingLocation | str | None) -> dict[str, Any] | None:
    if isinstance(value, BookingLocation):
        return _plain(asdict(value))
    return None


def location_display(value: BookingLocation | str | None) -> str:
    if isinstance(value, BookingLocation):
        return value.display
    return value or ""


def _plain(value: Any) -> Any:
    if is_dataclass(value):
        return _plain(asdict(value))
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, dict):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_plain(item) for item in value]
    return value


def _dialogue_state(value: Any) -> DialogueState:
    if isinstance(value, DialogueState):
        return value
    if isinstance(value, str):
        try:
            return DialogueState(value)
        except ValueError:
            return DialogueState.COLLECTING_DETAILS
    return DialogueState.COLLECTING_DETAILS


def _location_or_text(value: Any) -> BookingLocation | str | None:
    if value is None or isinstance(value, str):
        return value
    if isinstance(value, dict) and {"ref_id", "name", "display"}.issubset(value):
        return BookingLocation(
            ref_id=str(value.get("ref_id") or ""),
            name=str(value.get("name") or ""),
            display=str(value.get("display") or ""),
            address=value.get("address"),
        )
    return str(value)


def _pending_location(value: Any) -> PendingLocationResolution | None:
    if not isinstance(value, dict):
        return None
    return PendingLocationResolution(
        field_name=str(value.get("field_name") or ""),
        original_text=str(value.get("original_text") or ""),
        candidates=[
            LocationCandidate(
                ref_id=str(item.get("ref_id") or ""),
                name=str(item.get("name") or ""),
                display=str(item.get("display") or ""),
                address=item.get("address"),
            )
            for item in value.get("candidates") or []
            if isinstance(item, dict)
        ],
    )


def _booking(value: Any) -> MockBooking | None:
    if not isinstance(value, dict):
        return None
    return MockBooking(
        booking_id=str(value.get("booking_id") or ""),
        pickup=_location_or_text(value.get("pickup")) or "",
        destination=_location_or_text(value.get("destination")) or "",
        vehicle_type=str(value.get("vehicle_type") or ""),
        status=str(value.get("status") or "confirmed"),
    )


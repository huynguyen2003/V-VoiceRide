from dataclasses import dataclass

from schemas import (
    BookingLocation,
    ConversationContext,
    ConversationSlots,
    ConversationTurn,
    DeferredLocationResolution,
    DialogueState,
    LocationCandidate,
    MockBooking,
    PendingLocationResolution,
)

FIELD_ORDER = ("pickup", "destination", "vehicle_type")


@dataclass(frozen=True)
class ExtractedBookingSlots:
    pickup: str | None = None
    destination: str | None = None
    vehicle_type: str | None = None
    wants_confirmation: bool = False
    rejects_confirmation: bool = False


@dataclass(frozen=True)
class BookingSlotChange:
    field_name: str
    old_value: str
    new_value: str


def copy_context(turn: ConversationTurn) -> ConversationContext:
    if not turn.context:
        return ConversationContext(session_id=turn.session_id)

    booking = None
    if turn.context.booking:
        booking = MockBooking(
            booking_id=turn.context.booking.booking_id,
            pickup=_copy_booking_location(turn.context.booking.pickup) or "",
            destination=_copy_booking_location(turn.context.booking.destination) or "",
            vehicle_type=turn.context.booking.vehicle_type,
            status=turn.context.booking.status,
        )

    return ConversationContext(
        session_id=turn.session_id,
        state=turn.context.state,
        slots=ConversationSlots(
            pickup=_copy_booking_location(turn.context.slots.pickup),
            destination=_copy_booking_location(turn.context.slots.destination),
            vehicle_type=turn.context.slots.vehicle_type,
        ),
        pending_location=_copy_pending_location(turn.context.pending_location),
        deferred_locations=[
            DeferredLocationResolution(
                field_name=deferred.field_name,
                original_text=deferred.original_text,
            )
            for deferred in turn.context.deferred_locations
        ],
        last_assistant_message=turn.context.last_assistant_message,
        confirmed=turn.context.confirmed,
        booking=booking,
        draft_revision=turn.context.draft_revision,
        confirmation_revision=turn.context.confirmation_revision,
    )


def detect_booking_slot_changes(
    context: ConversationContext,
    extracted_slots: ExtractedBookingSlots,
) -> list[BookingSlotChange]:
    changes: list[BookingSlotChange] = []
    for field_name in FIELD_ORDER:
        current_value = getattr(context.slots, field_name)
        extracted_value = getattr(extracted_slots, field_name)
        if not current_value or not extracted_value:
            continue
        if slot_display(current_value) == extracted_value:
            continue
        changes.append(
            BookingSlotChange(
                field_name=field_name,
                old_value=slot_display(current_value),
                new_value=extracted_value,
            )
        )
    return changes


def update_booking_context(
    context: ConversationContext,
    extracted_slots: ExtractedBookingSlots,
) -> ConversationContext:
    if extracted_slots.pickup:
        context.slots.pickup = extracted_slots.pickup
    if extracted_slots.destination:
        context.slots.destination = extracted_slots.destination
    if extracted_slots.vehicle_type:
        context.slots.vehicle_type = extracted_slots.vehicle_type
    return context


def get_missing_booking_fields(context: ConversationContext) -> list[str]:
    return [field_name for field_name in FIELD_ORDER if not getattr(context.slots, field_name)]


def next_collection_state(context: ConversationContext) -> DialogueState:
    if get_missing_booking_fields(context):
        return DialogueState.COLLECTING_DETAILS
    return DialogueState.AWAITING_CONFIRMATION


def mark_draft_changed(context: ConversationContext) -> None:
    context.draft_revision += 1
    context.confirmation_revision = None
    context.confirmed = False
    context.booking = None


def slot_snapshot(context: ConversationContext) -> tuple[str, str, str]:
    return (
        slot_display(context.slots.pickup),
        slot_display(context.slots.destination),
        context.slots.vehicle_type or "",
    )


def discard_exact_location_duplicates(
    context: ConversationContext,
    extracted: ExtractedBookingSlots,
) -> None:
    for field_name in ("pickup", "destination"):
        current_value = slot_display(getattr(context.slots, field_name))
        if current_value and getattr(extracted, field_name) == current_value:
            object.__setattr__(extracted, field_name, None)


def slot_display(value: BookingLocation | str | None) -> str:
    if isinstance(value, BookingLocation):
        return value.display
    return value or ""


def _copy_booking_location(value: BookingLocation | str | None) -> BookingLocation | str | None:
    if isinstance(value, BookingLocation):
        return BookingLocation(
            ref_id=value.ref_id,
            name=value.name,
            display=value.display,
            address=value.address,
        )
    return value


def _copy_pending_location(
    pending_location: PendingLocationResolution | None,
) -> PendingLocationResolution | None:
    if pending_location is None:
        return None
    return PendingLocationResolution(
        field_name=pending_location.field_name,
        original_text=pending_location.original_text,
        candidates=[
            LocationCandidate(
                ref_id=candidate.ref_id,
                name=candidate.name,
                display=candidate.display,
                address=candidate.address,
            )
            for candidate in pending_location.candidates
        ],
    )

from dialogue.context_tools import (
    ExtractedBookingSlots,
    confirm_booking,
    copy_context,
    get_missing_booking_fields,
    update_booking_context,
)
from schemas import ConversationContext, ConversationSlots, ConversationTurn


def test_update_booking_context_only_overwrites_extracted_fields() -> None:
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(pickup="VinUni", destination="Bạch Mai"),
    )
    extracted_slots = ExtractedBookingSlots(vehicle_type="xe máy")

    updated_context = update_booking_context(context, extracted_slots)

    assert updated_context.slots.pickup == "VinUni"
    assert updated_context.slots.destination == "Bạch Mai"
    assert updated_context.slots.vehicle_type == "xe máy"


def test_get_missing_booking_fields_returns_ordered_fields() -> None:
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(pickup="VinUni"),
    )

    assert get_missing_booking_fields(context) == ["destination", "vehicle_type"]


def test_copy_context_does_not_mutate_original_turn_context() -> None:
    original_context = ConversationContext(
        session_id="old-session",
        slots=ConversationSlots(pickup="VinUni"),
    )

    copied_context = copy_context(
        ConversationTurn(
            session_id="new-session",
            message="test",
            context=original_context,
        )
    )
    copied_context.slots.pickup = "Hồ Gươm"

    assert original_context.slots.pickup == "VinUni"
    assert copied_context.session_id == "new-session"


def test_confirm_booking_sets_confirmed_flag() -> None:
    context = ConversationContext(session_id="session-1")

    confirmed_context = confirm_booking(context)

    assert confirmed_context.confirmed is True

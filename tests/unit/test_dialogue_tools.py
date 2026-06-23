from dialogue.workflows import (
    detect_booking_slot_changes,
    ExtractedBookingSlots,
    copy_context,
    get_missing_booking_fields,
    update_booking_context,
)
from dialogue.workflows.confirmation import ConfirmationWorkflow
from schemas import ConversationContext, ConversationSlots, ConversationTurn, MockBooking
import pytest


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


def test_detect_booking_slot_changes_returns_existing_field_updates() -> None:
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(destination="Bệnh viện Bạch Mai"),
    )
    extracted_slots = ExtractedBookingSlots(destination="Bệnh viện Việt Đức")

    changes = detect_booking_slot_changes(context, extracted_slots)

    assert len(changes) == 1
    assert changes[0].field_name == "destination"
    assert changes[0].old_value == "Bệnh viện Bạch Mai"
    assert changes[0].new_value == "Bệnh viện Việt Đức"


def test_detect_booking_slot_changes_does_not_guess_text_equivalence() -> None:
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(destination="Bệnh viện Bạch Mai"),
    )
    extracted_slots = ExtractedBookingSlots(destination="  bệnh viện   bạch mai ")

    changes = detect_booking_slot_changes(context, extracted_slots)

    assert len(changes) == 1
    assert changes[0].field_name == "destination"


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
        booking=MockBooking(
            booking_id="BK-12345678",
            pickup="VinUni",
            destination="Bệnh viện Bạch Mai",
            vehicle_type="xe 4 chỗ",
        ),
    )

    copied_context = copy_context(
        ConversationTurn(
            session_id="new-session",
            message="test",
            context=original_context,
        )
    )
    copied_context.slots.pickup = "Hồ Gươm"
    assert copied_context.booking is not None
    copied_context.booking.pickup = "Hồ Gươm"

    assert original_context.slots.pickup == "VinUni"
    assert original_context.booking is not None
    assert original_context.booking.pickup == "VinUni"
    assert copied_context.session_id == "new-session"


def test_confirm_booking_creates_mock_booking_when_required_fields_exist() -> None:
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(
            pickup="VinUni",
            destination="Bệnh viện Bạch Mai",
            vehicle_type="xe 4 chỗ",
        ),
    )

    confirmed_context = ConfirmationWorkflow().confirm(context).context

    assert confirmed_context.confirmed is True
    assert confirmed_context.booking is not None
    assert confirmed_context.booking.booking_id.startswith("BK-")
    assert len(confirmed_context.booking.booking_id) == 11
    assert confirmed_context.booking.pickup == "VinUni"
    assert confirmed_context.booking.destination == "Bệnh viện Bạch Mai"
    assert confirmed_context.booking.vehicle_type == "xe 4 chỗ"
    assert confirmed_context.booking.status == "mock_confirmed"


def test_confirm_booking_rejects_missing_required_fields() -> None:
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(destination="Bệnh viện Bạch Mai"),
    )

    with pytest.raises(ValueError, match="Cannot create booking"):
        ConfirmationWorkflow().confirm(context)


def test_confirm_booking_rejects_stale_readback_revision() -> None:
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(
            pickup="VinUni",
            destination="Bệnh viện Bạch Mai",
            vehicle_type="xe máy",
        ),
        draft_revision=2,
        confirmation_revision=1,
    )

    with pytest.raises(ValueError, match="stale confirmation"):
        ConfirmationWorkflow().confirm(context)

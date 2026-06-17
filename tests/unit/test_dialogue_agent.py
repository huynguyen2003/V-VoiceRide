from dialogue import BookingDialogueAgent, BookingSlotExtractor
from schemas import ConversationContext, ConversationSlots, ConversationTurn, MockBooking
from dialogue.context_tools import ExtractedBookingSlots


class FakeSlotExtractor(BookingSlotExtractor):
    def __init__(self, extracted_slots: ExtractedBookingSlots) -> None:
        self._extracted_slots = extracted_slots

    def extract(self, turn: ConversationTurn) -> ExtractedBookingSlots:
        return self._extracted_slots


def test_agent_asks_for_missing_destination() -> None:
    agent = BookingDialogueAgent(
        FakeSlotExtractor(ExtractedBookingSlots(pickup="VinUni"))
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="Tôi muốn đặt xe từ VinUni",
        )
    )

    assert reply.context.slots.pickup == "VinUni"
    assert reply.missing_fields == ["destination", "vehicle_type"]
    assert reply.assistant_message == "Bạn muốn đi đến đâu?"
    assert reply.reply_type == "ask_missing_field"
    assert reply.audio_key == "ask_destination"
    assert reply.tts_text == "Bạn muốn đi đến đâu?"


def test_agent_uses_extractor_result_for_short_answer() -> None:
    agent = BookingDialogueAgent(
        FakeSlotExtractor(ExtractedBookingSlots(destination="Bệnh viện Bạch Mai"))
    )
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(pickup="VinUni"),
        last_assistant_message="Bạn muốn đi đến đâu?",
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="Bệnh viện Bạch Mai",
            context=context,
        )
    )

    assert reply.context.slots.destination == "Bệnh viện Bạch Mai"
    assert reply.missing_fields == ["vehicle_type"]
    assert reply.assistant_message == "Bạn muốn đi loại xe nào?"
    assert reply.audio_key == "ask_vehicle_type"


def test_agent_confirms_changed_destination_before_asking_missing_pickup() -> None:
    agent = BookingDialogueAgent(
        FakeSlotExtractor(ExtractedBookingSlots(destination="Bệnh viện Việt Đức"))
    )
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(destination="Bệnh viện Bạch Mai"),
        last_assistant_message="Bạn muốn đón ở đâu?",
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="Đưa tôi đến bệnh viện Việt Đức",
            context=context,
        )
    )

    assert reply.context.slots.destination == "Bệnh viện Việt Đức"
    assert reply.missing_fields == ["pickup", "vehicle_type"]
    assert reply.assistant_message == (
        "Tôi đã cập nhật điểm đến thành Bệnh viện Việt Đức. Bạn muốn đón ở đâu?"
    )
    assert reply.tts_text == reply.assistant_message
    assert reply.audio_key == "ask_pickup"


def test_agent_confirms_changed_vehicle_type_before_confirmation() -> None:
    agent = BookingDialogueAgent(
        FakeSlotExtractor(ExtractedBookingSlots(vehicle_type="xe máy"))
    )
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(
            pickup="VinUni",
            destination="Bệnh viện Bạch Mai",
            vehicle_type="xe 4 chỗ",
        ),
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="Đổi sang xe máy",
            context=context,
        )
    )

    assert reply.context.slots.vehicle_type == "xe máy"
    assert reply.ready_for_confirmation is True
    assert reply.assistant_message.startswith("Tôi đã cập nhật loại xe thành xe máy.")
    assert "Bạn xác nhận đặt xe chứ?" in reply.assistant_message


def test_agent_asks_for_confirmation_when_form_is_complete() -> None:
    agent = BookingDialogueAgent(
        FakeSlotExtractor(
            ExtractedBookingSlots(
                pickup="VinUni",
                destination="Bệnh viện Bạch Mai",
                vehicle_type="xe 4 chỗ",
            )
        )
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="Tôi muốn đặt xe từ VinUni đến Bệnh viện Bạch Mai bằng xe 4 chỗ",
        )
    )

    assert reply.context.slots.pickup == "VinUni"
    assert reply.context.slots.destination == "Bệnh viện Bạch Mai"
    assert reply.context.slots.vehicle_type == "xe 4 chỗ"
    assert reply.ready_for_confirmation is True
    assert reply.confirmed is False
    assert reply.context.booking is None
    assert reply.reply_type == "confirm_booking_details"
    assert reply.audio_key is None
    assert "Bạn xác nhận đặt xe chứ?" in reply.assistant_message


def test_agent_confirms_booking() -> None:
    agent = BookingDialogueAgent(
        FakeSlotExtractor(ExtractedBookingSlots(wants_confirmation=True))
    )
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(
            pickup="VinUni",
            destination="Bệnh viện Bạch Mai",
            vehicle_type="xe 4 chỗ",
        ),
        last_assistant_message=(
            "Bạn muốn đặt xe 4 chỗ từ VinUni đến Bệnh viện Bạch Mai. "
            "Bạn xác nhận đặt xe chứ?"
        ),
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="Đúng rồi, xác nhận",
            context=context,
        )
    )

    assert reply.confirmed is True
    assert reply.context.confirmed is True
    assert reply.context.booking is not None
    assert reply.context.booking.booking_id.startswith("BK-")
    assert reply.context.booking.pickup == "VinUni"
    assert reply.context.booking.destination == "Bệnh viện Bạch Mai"
    assert reply.context.booking.vehicle_type == "xe 4 chỗ"
    assert reply.context.booking.status == "mock_confirmed"
    assert reply.reply_type == "booking_confirmed"
    assert "Booking mock đã được tạo." in reply.assistant_message
    assert "Mã booking: BK-" in reply.assistant_message
    assert "Trạng thái: mock_confirmed." in reply.assistant_message


def test_agent_clears_existing_booking_when_user_continues_after_confirmation() -> None:
    agent = BookingDialogueAgent(
        FakeSlotExtractor(ExtractedBookingSlots(destination="Bệnh viện Việt Đức"))
    )
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(
            pickup="VinUni",
            destination="Bệnh viện Bạch Mai",
            vehicle_type="xe 4 chỗ",
        ),
        confirmed=True,
        booking=MockBooking(
            booking_id="BK-12345678",
            pickup="VinUni",
            destination="Bệnh viện Bạch Mai",
            vehicle_type="xe 4 chỗ",
        ),
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="Đổi điểm đến sang bệnh viện Việt Đức",
            context=context,
        )
    )

    assert reply.context.confirmed is False
    assert reply.context.booking is None
    assert reply.context.slots.destination == "Bệnh viện Việt Đức"
    assert reply.ready_for_confirmation is True
    assert reply.reply_type == "confirm_booking_details"

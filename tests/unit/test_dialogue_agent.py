from dialogue import BookingDialogueAgent, BookingSlotExtractor
from dialogue.location_reply_interpreter import PendingLocationReply
from schemas import (
    BookingLocation,
    ConversationContext,
    ConversationSlots,
    ConversationTurn,
    LocationCandidate,
    MockBooking,
)
from dialogue.context_tools import ExtractedBookingSlots


class FakeSlotExtractor(BookingSlotExtractor):
    def __init__(self, extracted_slots: ExtractedBookingSlots) -> None:
        self._extracted_slots = extracted_slots

    def extract(self, turn: ConversationTurn) -> ExtractedBookingSlots:
        return self._extracted_slots


class FakeLocationResolver:
    def __init__(self, results_by_text: dict[str, list[LocationCandidate]]) -> None:
        self._results_by_text = results_by_text

    def search(self, text: str) -> list[LocationCandidate]:
        return self._results_by_text.get(text, [])


class FakePendingLocationReplyInterpreter:
    def __init__(self, reply: PendingLocationReply) -> None:
        self._reply = reply

    def interpret(self, user_message, pending_location):
        return self._reply


def candidate(name: str) -> LocationCandidate:
    return LocationCandidate(
        ref_id=f"ref-{name}",
        name=name,
        display=f"{name}, Hà Nội",
    )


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


def test_agent_ignores_existing_resolved_location_when_user_provides_vehicle_type() -> None:
    pickup = BookingLocation(
        ref_id="pickup-1",
        name="Cổng Số 1 Giải Phóng Bệnh Viện Bạch Mai",
        display="Cổng Số 1 Giải Phóng Bệnh Viện Bạch Mai, Phường Kim Liên, Thành phố Hà Nội",
        address="Phường Kim Liên, Thành phố Hà Nội",
    )
    destination = BookingLocation(
        ref_id="destination-1",
        name="265 Cầu Giấy",
        display="265 Cầu Giấy, Phường Cầu Giấy, Thành phố Hà Nội",
        address="Phường Cầu Giấy, Thành phố Hà Nội",
    )
    agent = BookingDialogueAgent(
        FakeSlotExtractor(
            ExtractedBookingSlots(
                pickup=pickup.display,
                vehicle_type="xe máy",
            )
        ),
        FakeLocationResolver(
            {
                pickup.display: [
                    candidate("Cổng Số 1 Giải Phóng Bệnh Viện Bạch Mai"),
                    candidate("Bệnh Viện Bạch Mai 78 Giải Phóng"),
                ]
            }
        ),
    )
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(
            pickup=pickup,
            destination=destination,
        ),
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="xe máy",
            context=context,
        )
    )

    assert reply.context.slots.pickup == pickup
    assert reply.context.slots.destination == destination
    assert reply.context.slots.vehicle_type == "xe máy"
    assert reply.reply_type == "confirm_booking_details"
    assert reply.ready_for_confirmation is True
    assert reply.context.pending_location is None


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


def test_agent_asks_user_to_choose_ambiguous_pickup_and_defers_destination() -> None:
    agent = BookingDialogueAgent(
        FakeSlotExtractor(
            ExtractedBookingSlots(
                pickup="Bạch Mai",
                destination="VinUni",
                vehicle_type="xe 4 chỗ",
            )
        ),
        FakeLocationResolver(
            {
                "Bạch Mai": [
                    candidate("Bệnh viện Bạch Mai"),
                    candidate("Phố Bạch Mai"),
                ],
                "VinUni": [candidate("VinUniversity")],
            }
        ),
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="Đón tôi ở Bạch Mai đi VinUni bằng xe 4 chỗ",
        )
    )

    assert reply.reply_type == "clarify_location"
    assert reply.context.slots.pickup is None
    assert reply.context.slots.destination is None
    assert reply.context.slots.vehicle_type is None
    assert reply.context.pending_location is not None
    assert reply.context.pending_location.field_name == "pickup"
    assert reply.context.deferred_locations[0].field_name == "destination"
    assert reply.context.deferred_locations[0].original_text == "VinUni"
    assert "1." in reply.assistant_message
    assert "2." in reply.assistant_message


def test_agent_sets_pending_choice_then_resolves_deferred_destination() -> None:
    from schemas import DeferredLocationResolution, PendingLocationResolution

    context = ConversationContext(
        session_id="session-1",
        pending_location=PendingLocationResolution(
            field_name="pickup",
            original_text="Bạch Mai",
            candidates=[
                candidate("Bệnh viện Bạch Mai"),
                candidate("Phố Bạch Mai"),
            ],
        ),
        deferred_locations=[
            DeferredLocationResolution(
                field_name="destination",
                original_text="VinUni",
            )
        ],
    )
    agent = BookingDialogueAgent(
        FakeSlotExtractor(ExtractedBookingSlots()),
        FakeLocationResolver({"VinUni": [candidate("VinUniversity")]}),
        FakePendingLocationReplyInterpreter(PendingLocationReply(action="select", selected_index=0)),
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="số 1",
            context=context,
        )
    )

    assert reply.context.pending_location is None
    assert reply.context.deferred_locations == []
    assert reply.context.slots.pickup is not None
    assert reply.context.slots.destination is not None
    assert reply.context.slots.pickup.name == "Bệnh viện Bạch Mai"
    assert reply.context.slots.destination.name == "VinUniversity"
    assert reply.missing_fields == ["vehicle_type"]


def test_agent_accepts_refined_location_text_when_pending_candidates_are_wrong() -> None:
    from schemas import DeferredLocationResolution, PendingLocationResolution

    context = ConversationContext(
        session_id="session-1",
        pending_location=PendingLocationResolution(
            field_name="pickup",
            original_text="Bạch Mai",
            candidates=[
                candidate("Phường Bạch Mai"),
                candidate("Kfc Bạch Mai"),
            ],
        ),
        deferred_locations=[
            DeferredLocationResolution(
                field_name="destination",
                original_text="VinUni",
            )
        ],
    )
    agent = BookingDialogueAgent(
        FakeSlotExtractor(ExtractedBookingSlots()),
        FakeLocationResolver(
            {
                "Bệnh viện Bạch Mai": [candidate("Bệnh viện Bạch Mai")],
                "VinUni": [candidate("VinUniversity")],
            }
        ),
        FakePendingLocationReplyInterpreter(
            PendingLocationReply(action="refine", refined_text="Bệnh viện Bạch Mai")
        ),
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="Tôi muốn đón ở Bệnh viện Bạch Mai",
            context=context,
        )
    )

    assert reply.context.pending_location is None
    assert reply.context.deferred_locations == []
    assert reply.context.slots.pickup is not None
    assert reply.context.slots.destination is not None
    assert reply.context.slots.pickup.name == "Bệnh viện Bạch Mai"
    assert reply.context.slots.destination.name == "VinUniversity"
    assert reply.missing_fields == ["vehicle_type"]


def test_agent_accepts_existing_candidate_name_from_pending_reply_interpreter() -> None:
    from schemas import DeferredLocationResolution, PendingLocationResolution

    context = ConversationContext(
        session_id="session-1",
        pending_location=PendingLocationResolution(
            field_name="pickup",
            original_text="Bạch Mai",
            candidates=[
                candidate("Bệnh viện Bạch Mai"),
                candidate("Phố Bạch Mai"),
            ],
        ),
        deferred_locations=[
            DeferredLocationResolution(
                field_name="destination",
                original_text="VinUni",
            )
        ],
    )
    agent = BookingDialogueAgent(
        FakeSlotExtractor(ExtractedBookingSlots()),
        FakeLocationResolver({"VinUni": [candidate("VinUniversity")]}),
        FakePendingLocationReplyInterpreter(PendingLocationReply(action="select", selected_index=0)),
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="Bệnh viện Bạch Mai",
            context=context,
        )
    )

    assert reply.context.pending_location is None
    assert reply.context.deferred_locations == []
    assert reply.context.slots.pickup is not None
    assert reply.context.slots.destination is not None
    assert reply.context.slots.pickup.name == "Bệnh viện Bạch Mai"
    assert reply.context.slots.destination.name == "VinUniversity"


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

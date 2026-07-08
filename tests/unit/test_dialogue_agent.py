from dialogue import (
    BookingDialogueAgent,
    ChangeBookingFieldAction,
    ConfirmBookingAction,
    ReadbackAction,
    RefineLocationAction,
    RejectConfirmationAction,
    SelectLocationAction,
    StartBookingAction,
    UnsupportedAction,
    UpdateDestinationAction,
    UpdatePickupAction,
    UpdateVehicleTypeAction,
    UpdateBookingSlotsAction,
)
from schemas import (
    BookingLocation,
    ConversationContext,
    ConversationSlots,
    ConversationTurn,
    DialogueState,
    LocationCandidate,
    MockBooking,
)
from dialogue.workflows import ExtractedBookingSlots
from dialogue import LocationInput


class FakeSlotExtractor:
    def __init__(self, extracted_slots: ExtractedBookingSlots) -> None:
        self._extracted_slots = extracted_slots

    def select(self, turn: ConversationTurn, context: ConversationContext):
        if self._extracted_slots.wants_confirmation:
            return ConfirmBookingAction()
        if self._extracted_slots.rejects_confirmation:
            return RejectConfirmationAction()
        provided = [
            value
            for value in (
                self._extracted_slots.pickup,
                self._extracted_slots.destination,
                self._extracted_slots.vehicle_type,
            )
            if value is not None
        ]
        if len(provided) == 1:
            if self._extracted_slots.pickup:
                return UpdatePickupAction(
                    pickup=LocationInput(
                        text=self._extracted_slots.pickup,
                        kind="specific",
                    )
                )
            if self._extracted_slots.destination:
                return UpdateDestinationAction(
                    destination=LocationInput(
                        text=self._extracted_slots.destination,
                        kind="specific",
                    )
                )
            return UpdateVehicleTypeAction(
                vehicle_type=self._extracted_slots.vehicle_type or ""
            )
        return UpdateBookingSlotsAction(
            pickup=(
                LocationInput(text=self._extracted_slots.pickup, kind="specific")
                if self._extracted_slots.pickup
                else None
            ),
            destination=(
                LocationInput(text=self._extracted_slots.destination, kind="specific")
                if self._extracted_slots.destination
                else None
            ),
            vehicle_type=self._extracted_slots.vehicle_type,
        )


class FakeActionSelector:
    def __init__(self, action) -> None:
        self._action = action

    def select(self, turn: ConversationTurn, context: ConversationContext):
        return self._action


class FakeLocationResolver:
    def __init__(self, results_by_text: dict[str, list[LocationCandidate]]) -> None:
        self._results_by_text = results_by_text

    def search(self, text: str) -> list[LocationCandidate]:
        return self._results_by_text.get(text, [])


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
    assert reply.assistant_message == "Bạn muốn đi đến đâu ạ?"
    assert reply.reply_type == "ask_missing_field"
    assert reply.audio_key == "ask_destination"
    assert reply.tts_text == "Bạn muốn đi đến đâu ạ?"


def test_agent_greets_without_invalid_request_message() -> None:
    agent = BookingDialogueAgent(FakeActionSelector(UnsupportedAction(reason="greeting")))

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="xin chào",
        )
    )

    assert reply.reply_type == "invalid_action"
    assert reply.assistant_message == "Xin chào, mình là trợ lý đặt xe. Bạn cần mình hỗ trợ gì ạ?"


def test_agent_keeps_location_choice_context_when_user_greets_mid_clarification() -> None:
    from schemas import PendingLocationResolution

    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.CLARIFYING_LOCATION,
        pending_location=PendingLocationResolution(
            field_name="destination",
            original_text="Mỹ Đình",
            candidates=[
                candidate("1 Mỹ Đình"),
                candidate("125a Mỹ Đình"),
            ],
        ),
    )
    agent = BookingDialogueAgent(
        FakeActionSelector(UnsupportedAction(reason="greeting"))
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="xin chào",
            context=context,
        )
    )

    assert reply.reply_type == "invalid_action"
    assert reply.context.state == DialogueState.CLARIFYING_LOCATION
    assert reply.context.pending_location is not None
    assert "lựa chọn địa điểm" in reply.assistant_message
    assert "Xin chào" not in reply.assistant_message


def test_agent_starts_booking_by_asking_first_missing_field() -> None:
    agent = BookingDialogueAgent(FakeActionSelector(StartBookingAction()))

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="Tôi muốn đặt xe",
        )
    )

    assert reply.reply_type == "ask_missing_field"
    assert reply.missing_fields == ["pickup", "destination", "vehicle_type"]
    assert reply.assistant_message == "Bạn muốn được đón ở đâu ạ?"


def test_agent_requests_specific_address_for_personal_pickup_reference() -> None:
    agent = BookingDialogueAgent(
        FakeActionSelector(
            UpdatePickupAction(
                pickup=LocationInput(
                    text="nhà tôi",
                    kind="personal_reference",
                )
            )
        ),
        FakeLocationResolver(
            {"nhà tôi": [candidate("Quán Nhà Tôi")]}
        ),
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="Đón tôi ở nhà tôi",
        )
    )

    assert reply.context.slots.pickup is None
    assert reply.context.pending_location is None
    assert reply.reply_type == "clarify_location"
    assert reply.assistant_message == "Bạn vui lòng cung cấp địa chỉ cụ thể cho điểm đón."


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
    assert reply.assistant_message == "Bạn muốn đi bằng loại xe nào ạ?"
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
        "Mình đã ghi nhận điểm đến là Bệnh viện Việt Đức. Bạn muốn được đón ở đâu ạ?"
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
    assert reply.assistant_message.startswith("Mình đã ghi nhận loại xe là xe máy.")
    assert "Bạn xác nhận giúp mình nhé?" in reply.assistant_message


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
        FakeActionSelector(
            UpdateBookingSlotsAction(
                pickup=LocationInput(text=pickup.display, kind="specific"),
                destination=LocationInput(
                    text=destination.display,
                    kind="specific",
                ),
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


def test_agent_repeats_last_response_without_overwriting_last_message() -> None:
    last_message = "Bạn muốn đi đến đâu ạ?"
    agent = BookingDialogueAgent(
        FakeActionSelector(ReadbackAction(scope="last_response"))
    )
    context = ConversationContext(
        session_id="session-1",
        last_assistant_message=last_message,
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="nhắc lại câu vừa rồi",
            context=context,
        )
    )

    assert reply.reply_type == "readback"
    assert reply.assistant_message == last_message
    assert reply.tts_text == last_message
    assert reply.context.last_assistant_message == last_message


def test_agent_reads_back_both_for_ambiguous_request_and_keeps_confirmation_valid() -> None:
    last_message = "Bạn kiểm tra lại thông tin giúp mình nhé."
    agent = BookingDialogueAgent(FakeActionSelector(ReadbackAction(scope="both")))
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(
            pickup="VinUni",
            destination="Bệnh viện Bạch Mai",
            vehicle_type="xe máy",
        ),
        last_assistant_message=last_message,
        draft_revision=2,
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="đọc lại giúp tôi",
            context=context,
        )
    )

    assert reply.reply_type == "readback"
    assert "Câu trả lời vừa rồi của mình là" in reply.assistant_message
    assert last_message in reply.assistant_message
    assert "Thông tin chuyến đi hiện có" in reply.assistant_message
    assert "VinUni" in reply.assistant_message
    assert "Bệnh viện Bạch Mai" in reply.assistant_message
    assert reply.ready_for_confirmation is True
    assert reply.context.state == DialogueState.AWAITING_CONFIRMATION
    assert reply.context.confirmation_revision == 2
    assert reply.context.booking is None
    assert reply.context.last_assistant_message == last_message


def test_agent_does_not_duplicate_booking_summary_when_last_message_is_confirmation() -> None:
    last_message = "Mình sẽ đặt xe máy từ VinUni đến Bệnh viện Bạch Mai. Bạn xác nhận giúp mình nhé?"
    agent = BookingDialogueAgent(FakeActionSelector(ReadbackAction(scope="both")))
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.AWAITING_CONFIRMATION,
        slots=ConversationSlots(
            pickup="VinUni",
            destination="Bệnh viện Bạch Mai",
            vehicle_type="xe máy",
        ),
        last_assistant_message=last_message,
        draft_revision=1,
        confirmation_revision=1,
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="đọc lại giúp tôi",
            context=context,
        )
    )

    assert reply.reply_type == "readback"
    assert reply.assistant_message == last_message
    assert reply.ready_for_confirmation is True
    assert reply.context.confirmation_revision == 1


def test_agent_reads_back_confirmed_booking_from_context() -> None:
    booking = MockBooking(
        booking_id="BK-12345678",
        pickup="VinUni",
        destination="Bệnh viện Bạch Mai",
        vehicle_type="xe máy",
    )
    agent = BookingDialogueAgent(FakeActionSelector(ReadbackAction(scope="booking")))
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.BOOKING_CONFIRMED,
        slots=ConversationSlots(
            pickup=booking.pickup,
            destination=booking.destination,
            vehicle_type=booking.vehicle_type,
        ),
        confirmed=True,
        booking=booking,
        last_assistant_message="Mình đã tạo booking thử nghiệm cho bạn.",
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="đọc lại booking",
            context=context,
        )
    )

    assert reply.reply_type == "readback"
    assert reply.confirmed is False
    assert reply.context.confirmed is True
    assert "Thông tin booking hiện có" in reply.assistant_message
    assert "Mã booking: BK-12345678" in reply.assistant_message
    assert "VinUni" in reply.assistant_message
    assert "Bệnh viện Bạch Mai" in reply.assistant_message
    assert reply.context.booking == booking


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
        state=DialogueState.CLARIFYING_LOCATION,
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
        FakeActionSelector(SelectLocationAction(candidate_number=1)),
        FakeLocationResolver({"VinUni": [candidate("VinUniversity")]}),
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
        state=DialogueState.CLARIFYING_LOCATION,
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
        FakeActionSelector(
            RefineLocationAction(query="Bệnh viện Bạch Mai")
        ),
        FakeLocationResolver(
            {
                "Bệnh viện Bạch Mai": [candidate("Bệnh viện Bạch Mai")],
                "VinUni": [candidate("VinUniversity")],
            }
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
    assert reply.assistant_message.startswith(
        "Mình đã ghi nhận điểm đón là Bệnh viện Bạch Mai, Hà Nội."
    )


def test_agent_accepts_existing_candidate_name_from_pending_reply_interpreter() -> None:
    from schemas import DeferredLocationResolution, PendingLocationResolution

    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.CLARIFYING_LOCATION,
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
        FakeActionSelector(SelectLocationAction(candidate_number=1)),
        FakeLocationResolver({"VinUni": [candidate("VinUniversity")]}),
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


def test_agent_selects_first_user_facing_destination_number() -> None:
    from schemas import PendingLocationResolution

    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.CLARIFYING_LOCATION,
        pending_location=PendingLocationResolution(
            field_name="destination",
            original_text="Bạch Mai",
            candidates=[
                candidate("Phường Bạch Mai"),
                candidate("Benson Bạch Mai"),
            ],
        ),
    )
    agent = BookingDialogueAgent(
        FakeActionSelector(SelectLocationAction(candidate_number=1)),
        FakeLocationResolver({}),
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="1",
            context=context,
        )
    )

    assert reply.context.pending_location is None
    assert reply.context.slots.destination is not None
    assert reply.context.slots.destination.name == "Phường Bạch Mai"
    assert reply.missing_fields == ["pickup", "vehicle_type"]


def test_agent_refines_pending_pickup_without_reclarifying_existing_destination() -> None:
    from schemas import DeferredLocationResolution, PendingLocationResolution

    destination = BookingLocation(
        ref_id="destination-1",
        name="Benson Bạch Mai",
        display="Benson Bạch Mai Bạch Mai, Phường Bạch Mai, Thành phố Hà Nội",
        address="Bạch Mai, Phường Bạch Mai, Thành phố Hà Nội",
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.CLARIFYING_LOCATION,
        slots=ConversationSlots(destination=destination),
        pending_location=PendingLocationResolution(
            field_name="pickup",
            original_text="Mỹ Đình",
            candidates=[
                candidate("1 Mỹ Đình"),
                candidate("125a Mỹ Đình"),
            ],
        ),
        deferred_locations=[
            DeferredLocationResolution(
                field_name="destination",
                original_text=destination.display,
            )
        ],
    )
    pickup_text = "Mỹ Đình Mỹ Đình, Phường Từ Liêm, Thành phố Hà Nội"
    agent = BookingDialogueAgent(
        FakeActionSelector(RefineLocationAction(query=pickup_text)),
        FakeLocationResolver({pickup_text: [candidate("1 Mỹ Đình Mỹ Đình")]}),
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message=pickup_text,
            context=context,
        )
    )

    assert reply.context.pending_location is None
    assert reply.context.deferred_locations == []
    assert reply.context.slots.pickup is not None
    assert reply.context.slots.pickup.name == "1 Mỹ Đình Mỹ Đình"
    assert reply.context.slots.destination == destination
    assert reply.reply_type == "ask_missing_field"
    assert reply.missing_fields == ["vehicle_type"]


def test_agent_ignores_extractor_echo_of_current_destination_while_clarifying_pickup() -> None:
    destination = BookingLocation(
        ref_id="destination-1",
        name="Benson Bạch Mai",
        display="Benson Bạch Mai Bạch Mai, Phường Bạch Mai, Thành phố Hà Nội",
        address="Bạch Mai, Phường Bạch Mai, Thành phố Hà Nội",
    )
    agent = BookingDialogueAgent(
        FakeSlotExtractor(
            ExtractedBookingSlots(
                pickup="Mỹ Đình",
                destination=destination.display,
            )
        ),
        FakeLocationResolver(
            {
                "Mỹ Đình": [
                    candidate("1 Mỹ Đình"),
                    candidate("125a Mỹ Đình"),
                ]
            }
        ),
    )
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(destination=destination),
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="Mỹ Đình",
            context=context,
        )
    )

    assert reply.reply_type == "clarify_location"
    assert reply.context.pending_location is not None
    assert reply.context.pending_location.field_name == "pickup"
    assert reply.context.deferred_locations == []
    assert reply.context.slots.destination == destination


def test_agent_confirms_booking() -> None:
    agent = BookingDialogueAgent(
        FakeSlotExtractor(ExtractedBookingSlots(wants_confirmation=True))
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.AWAITING_CONFIRMATION,
        confirmation_revision=0,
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
    assert reply.context.booking.status == "confirmed"
    assert reply.reply_type == "booking_confirmed"
    assert "Mình đã tạo booking thử nghiệm cho bạn." in reply.assistant_message
    assert "Mã booking: BK-" in reply.assistant_message
    assert "Trạng thái: confirmed." in reply.assistant_message


def test_agent_handles_declined_confirmation_without_repeating_confirmation() -> None:
    agent = BookingDialogueAgent(
        FakeSlotExtractor(ExtractedBookingSlots(rejects_confirmation=True))
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.AWAITING_CONFIRMATION,
        confirmation_revision=0,
        slots=ConversationSlots(
            pickup="Hải Sản Tươi Sạch Hà Tĩnh",
            destination="1 Mỹ Đình Mỹ Đình",
            vehicle_type="máy bay",
        ),
        last_assistant_message=(
            "Bạn muốn đặt máy bay từ Hải Sản Tươi Sạch Hà Tĩnh đến 1 Mỹ Đình Mỹ Đình. "
            "Bạn xác nhận đặt xe chứ?"
        ),
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="không",
            context=context,
        )
    )

    assert reply.context.booking is None
    assert reply.context.confirmed is False
    assert reply.confirmed is False
    assert reply.ready_for_confirmation is False
    assert reply.reply_type == "confirmation_declined"
    assert reply.missing_fields == []
    assert reply.assistant_message == (
        "Bạn muốn mình sửa thông tin nào: điểm đón, điểm đến hay loại xe?"
    )
    assert "Bạn xác nhận giúp mình nhé?" not in reply.assistant_message


def test_agent_reopens_destination_after_declined_confirmation_prompt() -> None:
    agent = BookingDialogueAgent(
        FakeActionSelector(ChangeBookingFieldAction(field_name="destination")),
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.SELECTING_FIELD_TO_CHANGE,
        slots=ConversationSlots(
            pickup="Hải Sản Tươi Sạch Hà Tĩnh",
            destination="1 Mỹ Đình Mỹ Đình",
            vehicle_type="máy bay",
        ),
        last_assistant_message="Ban muon thay doi thong tin nao: diem don, diem den hay loai xe?",
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="diem den",
            context=context,
        )
    )

    assert reply.context.slots.pickup == "Hải Sản Tươi Sạch Hà Tĩnh"
    assert reply.context.slots.destination is None
    assert reply.context.slots.vehicle_type == "máy bay"
    assert reply.reply_type == "ask_missing_field"
    assert reply.audio_key == "ask_destination"
    assert reply.missing_fields == ["destination"]


def test_agent_does_not_infer_state_from_last_assistant_message() -> None:
    agent = BookingDialogueAgent(
        FakeActionSelector(ChangeBookingFieldAction(field_name="destination"))
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.COLLECTING_DETAILS,
        slots=ConversationSlots(
            pickup="VinUni",
            destination="Bệnh viện Bạch Mai",
            vehicle_type="xe máy",
        ),
        last_assistant_message="Bạn muốn thay đổi thông tin nào?",
    )

    reply = agent.run(ConversationTurn("session-1", "Điểm đến", context))

    assert reply.reply_type == "invalid_action"
    assert reply.context.slots.destination == "Bệnh viện Bạch Mai"


def test_agent_reopens_destination_after_declined_confirmation_change_command() -> None:
    agent = BookingDialogueAgent(
        FakeActionSelector(ChangeBookingFieldAction(field_name="destination")),
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.SELECTING_FIELD_TO_CHANGE,
        slots=ConversationSlots(
            pickup="Hải Sản Tươi Sạch Hà Tĩnh",
            destination="1 Mỹ Đình Mỹ Đình",
            vehicle_type="máy bay",
        ),
        last_assistant_message="Ban muon thay doi thong tin nao: diem don, diem den hay loai xe?",
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="doi diem den",
            context=context,
        )
    )

    assert reply.context.slots.pickup == "Hải Sản Tươi Sạch Hà Tĩnh"
    assert reply.context.slots.destination is None
    assert reply.context.slots.vehicle_type == "máy bay"
    assert reply.reply_type == "ask_missing_field"
    assert reply.audio_key == "ask_destination"
    assert reply.missing_fields == ["destination"]


def test_agent_reopens_pickup_after_declined_confirmation_prompt() -> None:
    agent = BookingDialogueAgent(
        FakeActionSelector(ChangeBookingFieldAction(field_name="pickup")),
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.SELECTING_FIELD_TO_CHANGE,
        slots=ConversationSlots(
            pickup="Hải Sản Tươi Sạch Hà Tĩnh",
            destination="1 Mỹ Đình Mỹ Đình",
            vehicle_type="máy bay",
        ),
        last_assistant_message="Ban muon thay doi thong tin nao: diem don, diem den hay loai xe?",
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="diem don",
            context=context,
        )
    )

    assert reply.context.slots.pickup is None
    assert reply.context.slots.destination == "1 Mỹ Đình Mỹ Đình"
    assert reply.context.slots.vehicle_type == "máy bay"
    assert reply.reply_type == "ask_missing_field"
    assert reply.audio_key == "ask_pickup"
    assert reply.missing_fields == ["pickup"]


def test_agent_reopens_vehicle_type_after_declined_confirmation_prompt() -> None:
    agent = BookingDialogueAgent(
        FakeActionSelector(ChangeBookingFieldAction(field_name="vehicle_type")),
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.SELECTING_FIELD_TO_CHANGE,
        slots=ConversationSlots(
            pickup="Hải Sản Tươi Sạch Hà Tĩnh",
            destination="1 Mỹ Đình Mỹ Đình",
            vehicle_type="máy bay",
        ),
        last_assistant_message="Ban muon thay doi thong tin nao: diem don, diem den hay loai xe?",
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="loai xe",
            context=context,
        )
    )

    assert reply.context.slots.pickup == "Hải Sản Tươi Sạch Hà Tĩnh"
    assert reply.context.slots.destination == "1 Mỹ Đình Mỹ Đình"
    assert reply.context.slots.vehicle_type is None
    assert reply.reply_type == "ask_missing_field"
    assert reply.audio_key == "ask_vehicle_type"
    assert reply.missing_fields == ["vehicle_type"]


def test_agent_reopens_vehicle_type_for_short_vehicle_reply_after_decline() -> None:
    agent = BookingDialogueAgent(
        FakeActionSelector(ChangeBookingFieldAction(field_name="vehicle_type")),
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.SELECTING_FIELD_TO_CHANGE,
        slots=ConversationSlots(
            pickup="Yamaha Hà Nội",
            destination="125a Mỹ Đình Mỹ Đình",
            vehicle_type="máy bay",
        ),
        last_assistant_message="Bạn muốn thay đổi thông tin nào: điểm đón, điểm đến hay loại xe?",
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="xe",
            context=context,
        )
    )

    assert reply.context.slots.pickup == "Yamaha Hà Nội"
    assert reply.context.slots.destination == "125a Mỹ Đình Mỹ Đình"
    assert reply.context.slots.vehicle_type is None
    assert reply.reply_type == "ask_missing_field"
    assert reply.audio_key == "ask_vehicle_type"
    assert reply.missing_fields == ["vehicle_type"]


def test_agent_accepts_new_destination_after_declined_confirmation_prompt() -> None:
    agent = BookingDialogueAgent(
        FakeSlotExtractor(ExtractedBookingSlots(destination="Bệnh viện Bạch Mai")),
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.SELECTING_FIELD_TO_CHANGE,
        slots=ConversationSlots(
            pickup="Hải Sản Tươi Sạch Hà Tĩnh",
            destination="1 Mỹ Đình Mỹ Đình",
            vehicle_type="máy bay",
        ),
        last_assistant_message="Bạn muốn thay đổi thông tin nào: điểm đón, điểm đến hay loại xe?",
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="đổi điểm đến sang Bệnh viện Bạch Mai",
            context=context,
        )
    )

    assert reply.context.slots.destination == "Bệnh viện Bạch Mai"
    assert reply.reply_type == "confirm_booking_details"
    assert reply.ready_for_confirmation is True
    assert "Bạn xác nhận giúp mình nhé?" in reply.assistant_message


def test_agent_does_not_create_second_booking_when_user_reconfirms_after_confirmation() -> None:
    agent = BookingDialogueAgent(
        FakeSlotExtractor(ExtractedBookingSlots(wants_confirmation=True))
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.BOOKING_CONFIRMED,
        slots=ConversationSlots(
            pickup="Cafe New York",
            destination="Vnu Store",
            vehicle_type="máy bay",
        ),
        confirmed=True,
        booking=MockBooking(
            booking_id="BK-2616B1E2",
            pickup="Cafe New York",
            destination="Vnu Store",
            vehicle_type="máy bay",
        ),
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="okkk",
            context=context,
        )
    )

    assert reply.confirmed is True
    assert reply.context.confirmed is True
    assert reply.context.booking is not None
    assert reply.context.booking.booking_id == "BK-2616B1E2"
    assert "BK-2616B1E2" in reply.assistant_message
    assert "BK-51C9AF6B" not in reply.assistant_message
    assert reply.reply_type == "booking_confirmed"


def test_agent_reopens_destination_after_confirmed_booking_when_user_requests_change() -> None:
    booking = MockBooking(
        booking_id="BK-40E4CAFA",
        pickup="1 Mỹ Đình Mỹ Đình",
        destination="Kfc Bạch Mai",
        vehicle_type="xe máy",
    )
    agent = BookingDialogueAgent(
        FakeActionSelector(ChangeBookingFieldAction(field_name="destination"))
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.BOOKING_CONFIRMED,
        slots=ConversationSlots(
            pickup=booking.pickup,
            destination=booking.destination,
            vehicle_type=booking.vehicle_type,
        ),
        confirmed=True,
        booking=booking,
    )

    reply = agent.run(
        ConversationTurn(
            session_id="session-1",
            message="hủy đi, tôi muốn đổi địa điểm đến",
            context=context,
        )
    )

    assert reply.context.confirmed is False
    assert reply.context.booking is None
    assert reply.context.slots.pickup == booking.pickup
    assert reply.context.slots.destination is None
    assert reply.context.slots.vehicle_type == booking.vehicle_type
    assert reply.reply_type == "ask_missing_field"
    assert reply.audio_key == "ask_destination"
    assert reply.missing_fields == ["destination"]
    assert "BK-40E4CAFA" not in reply.assistant_message


def test_agent_clears_existing_booking_when_user_continues_after_confirmation() -> None:
    agent = BookingDialogueAgent(
        FakeSlotExtractor(ExtractedBookingSlots(destination="Bệnh viện Việt Đức"))
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.BOOKING_CONFIRMED,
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

from typing import Any

from dialogue import (
    ConfirmBookingAction,
    LLMDialogueActionSelector,
    LocationInput,
    ReadbackAction,
    SelectLocationAction,
    StartBookingAction,
    UpdateDestinationAction,
    UpdatePickupAction,
    UpdateVehicleTypeAction,
)
from dialogue.actions import UnsupportedAction
from llm import LLMProvider
from schemas import (
    ConversationContext,
    ConversationSlots,
    ConversationTurn,
    DialogueState,
    LocationCandidate,
    PendingLocationResolution,
)


class FakeLLMProvider(LLMProvider):
    def __init__(self, response: dict[str, Any]) -> None:
        self.response = response
        self.user_payload: dict[str, Any] = {}
        self.response_schema: dict[str, Any] | None = None

    def generate_json(
        self,
        system_prompt: str,
        user_payload: dict[str, Any],
        response_schema: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self.user_payload = user_payload
        self.response_schema = response_schema
        return self.response


def test_selector_maps_destination_update_and_passes_explicit_state() -> None:
    provider = FakeLLMProvider(
        {
            "result": {
                "action": "update_destination",
                "destination": {
                    "text": "Bệnh viện Bạch Mai",
                    "kind": "specific",
                },
            }
        }
    )
    selector = LLMDialogueActionSelector(provider)
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.COLLECTING_DETAILS,
        slots=ConversationSlots(pickup="VinUni"),
    )

    action = selector.select(
        ConversationTurn("session-1", "Đi Bệnh viện Bạch Mai", context),
        context,
    )

    assert isinstance(action, UpdateDestinationAction)
    assert action.destination == LocationInput(
        text="Bệnh viện Bạch Mai",
        kind="specific",
    )
    assert provider.user_payload["dialogue_state"] == "collecting_details"
    assert provider.response_schema is not None
    assert provider.response_schema["type"] == "object"
    assert provider.response_schema["properties"]["result"]["discriminator"][
        "propertyName"
    ] == "action"


def test_selector_preserves_display_candidate_number() -> None:
    provider = FakeLLMProvider(
        {"result": {"action": "select_location", "candidate_number": 2}}
    )
    selector = LLMDialogueActionSelector(provider)
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.CLARIFYING_LOCATION,
        pending_location=PendingLocationResolution(
            field_name="pickup",
            original_text="Bạch Mai",
            candidates=[
                LocationCandidate("1", "A", "A, Hà Nội"),
                LocationCandidate("2", "B", "B, Hà Nội"),
            ],
        ),
    )

    action = selector.select(ConversationTurn("session-1", "Số 2", context), context)

    assert isinstance(action, SelectLocationAction)
    assert action.candidate_number == 2


def test_selector_maps_confirmation_without_allowing_context_mutation() -> None:
    selector = LLMDialogueActionSelector(
        FakeLLMProvider({"result": {"action": "confirm_booking"}})
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.AWAITING_CONFIRMATION,
        slots=ConversationSlots("A", "B", "xe máy"),
        draft_revision=2,
        confirmation_revision=2,
    )

    action = selector.select(ConversationTurn("session-1", "Đúng rồi", context), context)

    assert isinstance(action, ConfirmBookingAction)
    assert context.booking is None


def test_selector_rejects_action_that_does_not_match_schema() -> None:
    selector = LLMDialogueActionSelector(
        FakeLLMProvider(
            {
                "result": {
                    "action": "select_location",
                    "candidate_number": "thứ hai",
                }
            }
        )
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.CLARIFYING_LOCATION,
    )

    action = selector.select(ConversationTurn("session-1", "Chọn thứ hai", context), context)

    assert isinstance(action, UnsupportedAction)
    assert action.reason == "invalid_action_schema"


def test_selector_maps_vehicle_only_intent_to_specialized_action() -> None:
    selector = LLMDialogueActionSelector(
        FakeLLMProvider(
            {
                "result": {
                    "action": "update_vehicle_type",
                    "vehicle_type": "xe máy",
                }
            }
        )
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.COLLECTING_DETAILS,
        slots=ConversationSlots(
            pickup="322 Mỹ Đình",
            destination="VinUni",
        ),
    )

    action = selector.select(
        ConversationTurn("session-1", "Tôi muốn đi xe máy", context),
        context,
    )

    assert isinstance(action, UpdateVehicleTypeAction)
    assert action.vehicle_type == "xe máy"


def test_selector_rejects_multi_slot_action_with_only_one_field() -> None:
    selector = LLMDialogueActionSelector(
        FakeLLMProvider(
            {
                "result": {
                    "action": "update_booking_slots",
                    "pickup": None,
                    "destination": None,
                    "vehicle_type": "xe máy",
                }
            }
        )
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.COLLECTING_DETAILS,
    )

    action = selector.select(
        ConversationTurn("session-1", "Tôi muốn đi xe máy", context),
        context,
    )

    assert isinstance(action, UnsupportedAction)


def test_selector_maps_concrete_pickup_correction_while_awaiting_confirmation() -> None:
    selector = LLMDialogueActionSelector(
        FakeLLMProvider(
            {
                "result": {
                    "action": "update_pickup",
                    "pickup": {
                        "text": "322 Mỹ Đình",
                        "kind": "specific",
                    },
                }
            }
        )
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.AWAITING_CONFIRMATION,
        slots=ConversationSlots(
            pickup="Quán Nhà Tôi",
            destination="144 Xuân Thủy",
            vehicle_type="xe 7 chỗ",
        ),
    )

    action = selector.select(
        ConversationTurn("session-1", "Tôi muốn đi từ 322 Mỹ Đình", context),
        context,
    )

    assert isinstance(action, UpdatePickupAction)
    assert action.pickup == LocationInput(text="322 Mỹ Đình", kind="specific")


def test_selector_preserves_location_detail_required_reason() -> None:
    selector = LLMDialogueActionSelector(
        FakeLLMProvider(
            {
                "result": {
                    "action": "unsupported",
                    "reason": "location_detail_required",
                }
            }
        )
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.COLLECTING_DETAILS,
    )

    action = selector.select(
        ConversationTurn("session-1", "Đón tôi ở nhà tôi", context),
        context,
    )

    assert isinstance(action, UnsupportedAction)
    assert action.reason == "location_detail_required"


def test_selector_classifies_personal_location_reference() -> None:
    selector = LLMDialogueActionSelector(
        FakeLLMProvider(
            {
                "result": {
                    "action": "update_pickup",
                    "pickup": {
                        "text": "nhà tôi",
                        "kind": "personal_reference",
                    },
                }
            }
        )
    )
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.COLLECTING_DETAILS,
    )

    action = selector.select(
        ConversationTurn("session-1", "Đón tôi ở nhà tôi", context),
        context,
    )

    assert isinstance(action, UpdatePickupAction)
    assert action.pickup.kind == "personal_reference"


def test_selector_maps_greeting_reason_from_llm() -> None:
    provider = FakeLLMProvider({"result": {"action": "unsupported", "reason": "greeting"}})
    selector = LLMDialogueActionSelector(provider)
    context = ConversationContext(session_id="session-1")

    action = selector.select(ConversationTurn("session-1", "xin chào", context), context)

    assert isinstance(action, UnsupportedAction)
    assert action.reason == "greeting"
    assert provider.user_payload["user_message"] == "xin chào"


def test_selector_maps_start_booking_from_llm() -> None:
    provider = FakeLLMProvider({"result": {"action": "start_booking"}})
    selector = LLMDialogueActionSelector(provider)
    context = ConversationContext(session_id="session-1")

    action = selector.select(
        ConversationTurn("session-1", "Tôi muốn đặt xe", context),
        context,
    )

    assert isinstance(action, StartBookingAction)
    assert provider.user_payload["user_message"] == "Tôi muốn đặt xe"


def test_selector_maps_location_number_from_llm() -> None:
    provider = FakeLLMProvider({"result": {"action": "select_location", "candidate_number": 2}})
    selector = LLMDialogueActionSelector(provider)
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.CLARIFYING_LOCATION,
        pending_location=PendingLocationResolution(
            field_name="destination",
            original_text="Mỹ Đình",
            candidates=[
                LocationCandidate("1", "A", "A, Hà Nội"),
                LocationCandidate("2", "B", "B, Hà Nội"),
            ],
        ),
    )

    action = selector.select(ConversationTurn("session-1", "2", context), context)

    assert isinstance(action, SelectLocationAction)
    assert action.candidate_number == 2
    assert provider.user_payload["user_message"] == "2"


def test_selector_maps_readback_scope_from_llm() -> None:
    provider = FakeLLMProvider({"result": {"action": "readback", "scope": "both"}})
    selector = LLMDialogueActionSelector(provider)
    context = ConversationContext(
        session_id="session-1",
        last_assistant_message="Bạn muốn đi đến đâu ạ?",
    )

    action = selector.select(ConversationTurn("session-1", "đọc lại giúp tôi", context), context)

    assert isinstance(action, ReadbackAction)
    assert action.scope == "both"

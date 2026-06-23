from typing import Any

from dialogue import LLMBookingSlotExtractor
from llm import LLMProvider
from schemas import ConversationContext, ConversationSlots, ConversationTurn


class FakeLLMProvider(LLMProvider):
    def __init__(self, response: dict[str, Any]) -> None:
        self.response = response
        self.system_prompt = ""
        self.user_payload: dict[str, Any] = {}

    def generate_json(
        self,
        system_prompt: str,
        user_payload: dict[str, Any],
    ) -> dict[str, Any]:
        self.system_prompt = system_prompt
        self.user_payload = user_payload
        return self.response


def test_llm_booking_slot_extractor_maps_json_to_slots() -> None:
    provider = FakeLLMProvider(
        {
            "pickup": "VinUni",
            "destination": "Bệnh viện Bạch Mai",
            "vehicle_type": "xe 4 chỗ",
            "wants_confirmation": False,
        }
    )
    extractor = LLMBookingSlotExtractor(provider)

    result = extractor.extract(
        ConversationTurn(
            session_id="session-1",
            message="Tôi muốn đặt xe từ VinUni đến Bạch Mai",
        )
    )

    assert result.pickup == "VinUni"
    assert result.destination == "Bệnh viện Bạch Mai"
    assert result.vehicle_type == "xe 4 chỗ"
    assert result.wants_confirmation is False
    assert result.rejects_confirmation is False


def test_llm_booking_slot_extractor_maps_declined_confirmation() -> None:
    provider = FakeLLMProvider(
        {
            "pickup": None,
            "destination": None,
            "vehicle_type": None,
            "wants_confirmation": False,
            "rejects_confirmation": True,
        }
    )
    extractor = LLMBookingSlotExtractor(provider)

    result = extractor.extract(
        ConversationTurn(
            session_id="session-1",
            message="không",
            context=ConversationContext(
                session_id="session-1",
                slots=ConversationSlots(
                    pickup="VinUni",
                    destination="Bệnh viện Bạch Mai",
                    vehicle_type="xe máy",
                ),
                last_assistant_message=(
                    "Bạn muốn đặt xe máy từ VinUni đến Bệnh viện Bạch Mai. "
                    "Bạn xác nhận đặt xe chứ?"
                ),
            ),
        )
    )

    assert result.pickup is None
    assert result.destination is None
    assert result.vehicle_type is None
    assert result.wants_confirmation is False
    assert result.rejects_confirmation is True


def test_llm_booking_slot_extractor_passes_context_payload_to_provider() -> None:
    provider = FakeLLMProvider(
        {
            "pickup": None,
            "destination": "Bệnh viện Bạch Mai",
            "vehicle_type": None,
            "wants_confirmation": False,
        }
    )
    extractor = LLMBookingSlotExtractor(provider)
    context = ConversationContext(
        session_id="session-1",
        slots=ConversationSlots(pickup="VinUni"),
        last_assistant_message="Bạn muốn đi đến đâu?",
    )

    extractor.extract(
        ConversationTurn(
            session_id="session-1",
            message="Bệnh viện Bạch Mai",
            context=context,
        )
    )

    assert provider.user_payload == {
        "current_slots": {
            "pickup": "VinUni",
            "destination": None,
            "vehicle_type": None,
        },
        "last_assistant_message": "Bạn muốn đi đến đâu?",
        "user_message": "Bệnh viện Bạch Mai",
    }

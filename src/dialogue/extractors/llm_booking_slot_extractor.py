from typing import Any

from llm import LLMProvider, create_llm_provider
from prompts import BOOKING_SLOT_EXTRACTION_SYSTEM_PROMPT
from schemas import ConversationSlots, ConversationTurn

from dialogue.context_tools import ExtractedBookingSlots

from .base import BookingSlotExtractor


class LLMBookingSlotExtractor(BookingSlotExtractor):
    def __init__(self, llm_provider: LLMProvider | None = None) -> None:
        self._llm_provider = llm_provider or create_llm_provider()

    def extract(self, turn: ConversationTurn) -> ExtractedBookingSlots:
        data = self._llm_provider.generate_json(
            system_prompt=BOOKING_SLOT_EXTRACTION_SYSTEM_PROMPT,
            user_payload=_user_payload(turn),
        )
        return _extraction_from_data(data)


def _user_payload(turn: ConversationTurn) -> dict[str, Any]:
    current_slots = turn.context.slots if turn.context else ConversationSlots()
    last_assistant_message = turn.context.last_assistant_message if turn.context else None
    return {
        "current_slots": {
            "pickup": current_slots.pickup,
            "destination": current_slots.destination,
            "vehicle_type": current_slots.vehicle_type,
        },
        "last_assistant_message": last_assistant_message,
        "user_message": turn.message,
    }


def _extraction_from_data(data: dict[str, Any]) -> ExtractedBookingSlots:
    return ExtractedBookingSlots(
        pickup=_optional_string(data.get("pickup")),
        destination=_optional_string(data.get("destination")),
        vehicle_type=_optional_string(data.get("vehicle_type")),
        wants_confirmation=bool(data.get("wants_confirmation")),
    )


def _optional_string(value: Any) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None

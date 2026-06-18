from typing import Any

from llm import LLMProvider, create_llm_provider
from prompts import BOOKING_SLOT_EXTRACTION_SYSTEM_PROMPT
from schemas import ConversationSlots, ConversationTurn

from dialogue.context_tools import ExtractedBookingSlots
from dialogue.context_tools import slot_display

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
            "pickup": _slot_payload_value(current_slots.pickup),
            "destination": _slot_payload_value(current_slots.destination),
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
        rejects_confirmation=bool(data.get("rejects_confirmation")),
    )


def _optional_string(value: Any) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _slot_payload_value(value: Any) -> str | None:
    display = slot_display(value)
    return display or None

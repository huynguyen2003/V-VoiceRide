import os

from .base import BookingDialogueService
from .booking_service import AgentBookingDialogueService


def create_booking_dialogue_service() -> BookingDialogueService:
    provider = os.getenv("DIALOGUE_PROVIDER", "agent").lower()
    if provider == "agent":
        return AgentBookingDialogueService()

    raise ValueError(f"DIALOGUE_PROVIDER không được hỗ trợ: {provider}")

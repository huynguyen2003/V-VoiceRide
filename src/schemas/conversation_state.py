from dataclasses import dataclass, field
from enum import Enum

from .booking import MockBooking
from .location import BookingLocation, DeferredLocationResolution, PendingLocationResolution


@dataclass
class ConversationSlots:
    """Required form fields collected during the booking conversation."""

    pickup: BookingLocation | str | None = None
    destination: BookingLocation | str | None = None
    vehicle_type: str | None = None


class DialogueState(str, Enum):
    """Explicit state of the booking conversation."""

    COLLECTING_DETAILS = "collecting_details"
    CLARIFYING_LOCATION = "clarifying_location"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    SELECTING_FIELD_TO_CHANGE = "selecting_field_to_change"
    BOOKING_CONFIRMED = "booking_confirmed"


@dataclass
class ConversationContext:
    """Conversation state returned after each chat or voice turn."""

    session_id: str
    state: DialogueState = DialogueState.COLLECTING_DETAILS
    slots: ConversationSlots = field(default_factory=ConversationSlots)
    pending_location: PendingLocationResolution | None = None
    deferred_locations: list[DeferredLocationResolution] = field(default_factory=list)
    last_assistant_message: str | None = None
    confirmed: bool = False
    booking: MockBooking | None = None
    draft_revision: int = 0
    confirmation_revision: int | None = None

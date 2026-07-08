"""Shared data schemas for module contracts."""

from .booking import MockBooking
from .conversation_api import (
    ChatRequest,
    ConversationReply,
    ConversationTurn,
    VoiceConversationReply,
    VoiceConversationTurn,
    VoiceRequest,
)
from .conversation_state import ConversationContext, ConversationSlots, DialogueState
from .location import (
    BookingLocation,
    DeferredLocationResolution,
    LocationCandidate,
    PendingLocationResolution,
)
from .speech import SpeechAudio, SpeechText

__all__ = [
    "BookingLocation",
    "ChatRequest",
    "ConversationContext",
    "ConversationReply",
    "ConversationSlots",
    "ConversationTurn",
    "DeferredLocationResolution",
    "DialogueState",
    "LocationCandidate",
    "MockBooking",
    "PendingLocationResolution",
    "SpeechAudio",
    "SpeechText",
    "VoiceConversationReply",
    "VoiceConversationTurn",
    "VoiceRequest",
]

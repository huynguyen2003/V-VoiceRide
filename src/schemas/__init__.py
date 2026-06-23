"""Shared data schemas for module contracts."""

from .conversation import (
    BookingLocation,
    ConversationContext,
    ConversationReply,
    ConversationSlots,
    ConversationTurn,
    DeferredLocationResolution,
    DialogueState,
    LocationCandidate,
    MockBooking,
    PendingLocationResolution,
    VoiceConversationReply,
    VoiceConversationTurn,
)
from .speech import SpeechAudio, SpeechText

__all__ = [
    "BookingLocation",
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
]

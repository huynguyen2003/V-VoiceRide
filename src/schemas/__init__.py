"""Shared data schemas for module contracts."""

from .conversation import (
    BookingLocation,
    ChatRequest,
    ConversationContext,
    ConversationReply,
    ConversationSlots,
    ConversationTurn,
    DeferredLocationResolution,
    DialogueState,
    LocationCandidate,
    MockBooking,
    PendingLocationResolution,
    VoiceRequest,
    VoiceConversationReply,
    VoiceConversationTurn,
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
    "VoiceRequest",
    "VoiceConversationReply",
    "VoiceConversationTurn",
]

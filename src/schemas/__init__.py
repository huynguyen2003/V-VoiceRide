"""Shared data schemas for module contracts."""

from .conversation import (
    ConversationContext,
    ConversationReply,
    ConversationSlots,
    ConversationTurn,
    MockBooking,
    VoiceConversationReply,
    VoiceConversationTurn,
)
from .speech import SpeechAudio, SpeechText

__all__ = [
    "ConversationContext",
    "ConversationReply",
    "ConversationSlots",
    "ConversationTurn",
    "MockBooking",
    "SpeechAudio",
    "SpeechText",
    "VoiceConversationReply",
    "VoiceConversationTurn",
]

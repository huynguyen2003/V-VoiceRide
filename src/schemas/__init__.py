"""Shared data schemas for module contracts."""

from .conversation import (
    ConversationContext,
    ConversationReply,
    ConversationSlots,
    ConversationTurn,
    VoiceConversationReply,
    VoiceConversationTurn,
)
from .speech import SpeechAudio, SpeechText

__all__ = [
    "ConversationContext",
    "ConversationReply",
    "ConversationSlots",
    "ConversationTurn",
    "SpeechAudio",
    "SpeechText",
    "VoiceConversationReply",
    "VoiceConversationTurn",
]

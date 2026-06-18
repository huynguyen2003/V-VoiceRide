"""Shared data schemas for module contracts."""

from .conversation import ConversationContext, ConversationSlots
from .speech import SpeechAudio, SpeechText

__all__ = [
    "ConversationContext",
    "ConversationSlots",
    "SpeechAudio",
    "SpeechText",
]

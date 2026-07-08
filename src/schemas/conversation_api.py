from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field

from .conversation_state import ConversationContext
from .speech import SpeechAudio, SpeechText


class ChatRequest(BaseModel):
    """Public chat input. Client-provided context is not trusted."""

    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=4000)


@dataclass
class ConversationTurn:
    """Input for one text dialogue turn."""

    session_id: str
    message: str
    context: ConversationContext | None = None


@dataclass
class ConversationReply:
    """Output for one dialogue turn."""

    session_id: str
    assistant_message: str
    context: ConversationContext
    missing_fields: list[str]
    reply_type: str
    audio_key: str | None = None
    tts_text: str | None = None
    tts_audio: SpeechAudio | None = None
    ready_for_confirmation: bool = False
    confirmed: bool = False


class VoiceRequest(BaseModel):
    """Public voice input. Backend loads conversation context from storage."""

    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(min_length=1, max_length=128)
    audio_base64: str | None = None
    audio_path: str | None = None
    mime_type: str = "audio/webm"
    language: str = "vi"


@dataclass
class VoiceConversationTurn:
    """Input for one voice dialogue turn."""

    session_id: str
    audio_base64: str | None = None
    audio_path: str | None = None
    mime_type: str = "audio/webm"
    language: str = "vi"
    context: ConversationContext | None = None


@dataclass
class VoiceConversationReply:
    """Voice dialogue output containing STT transcript and dialogue reply."""

    speech_text: SpeechText
    conversation_reply: ConversationReply

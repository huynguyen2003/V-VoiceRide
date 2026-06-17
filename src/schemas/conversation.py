from dataclasses import dataclass, field

from .speech import SpeechText


@dataclass
class ConversationSlots:
    """Thông tin cần thiết cho form đặt xe."""

    pickup: str | None = None
    destination: str | None = None
    vehicle_type: str | None = None


@dataclass
class MockBooking:
    """Booking mock được tạo sau khi người dùng xác nhận đầy đủ thông tin."""

    booking_id: str
    pickup: str
    destination: str
    vehicle_type: str
    status: str = "mock_confirmed"


@dataclass
class ConversationContext:
    """Trạng thái hội thoại đặt xe sau mỗi lượt chat hoặc voice."""

    session_id: str
    slots: ConversationSlots = field(default_factory=ConversationSlots)
    last_assistant_message: str | None = None
    confirmed: bool = False
    booking: MockBooking | None = None


@dataclass
class ConversationTurn:
    """Input của một lượt hội thoại."""

    session_id: str
    message: str
    context: ConversationContext | None = None


@dataclass
class ConversationReply:
    """Output của một lượt hội thoại."""

    session_id: str
    assistant_message: str
    context: ConversationContext
    missing_fields: list[str]
    reply_type: str
    audio_key: str | None = None
    tts_text: str | None = None
    ready_for_confirmation: bool = False
    confirmed: bool = False


@dataclass
class VoiceConversationTurn:
    """Input của một lượt hội thoại bằng giọng nói."""

    session_id: str
    audio_base64: str | None = None
    audio_path: str | None = None
    mime_type: str = "audio/webm"
    language: str = "vi"
    context: ConversationContext | None = None


@dataclass
class VoiceConversationReply:
    """Output gồm transcript STT và phản hồi hội thoại."""

    speech_text: SpeechText
    conversation_reply: ConversationReply

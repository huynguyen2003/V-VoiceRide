from dataclasses import dataclass, field
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from .speech import SpeechAudio, SpeechText


@dataclass
class LocationCandidate:
    """Dia diem Vietmap tra ve de nguoi dung chon."""

    ref_id: str
    name: str
    display: str
    address: str | None = None


@dataclass
class BookingLocation:
    """Dia diem da duoc chot cho booking."""

    ref_id: str
    name: str
    display: str
    address: str | None = None


@dataclass
class PendingLocationResolution:
    """Danh sach ung vien dang cho nguoi dung chon bang so."""

    field_name: str
    original_text: str
    candidates: list[LocationCandidate]


@dataclass
class DeferredLocationResolution:
    """Dia diem da trich xuat nhung se xu ly sau pending hien tai."""

    field_name: str
    original_text: str


@dataclass
class ConversationSlots:
    """Thông tin cần thiết cho form đặt xe."""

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
class MockBooking:
    """Booking mock được tạo sau khi người dùng xác nhận đầy đủ thông tin."""

    booking_id: str
    pickup: BookingLocation | str
    destination: BookingLocation | str
    vehicle_type: str
    status: str = "confirmed"


class ChatRequest(BaseModel):
    """Public chat input. Client-provided context is not trusted."""

    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=4000)


class VoiceRequest(BaseModel):
    """Public voice input. Backend loads conversation context from storage."""

    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(min_length=1, max_length=128)
    audio_base64: str | None = None
    audio_path: str | None = None
    mime_type: str = "audio/webm"
    language: str = "vi"


@dataclass
class ConversationContext:
    """Trạng thái hội thoại đặt xe sau mỗi lượt chat hoặc voice."""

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
    tts_audio: SpeechAudio | None = None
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

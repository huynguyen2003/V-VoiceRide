from dataclasses import dataclass, field


@dataclass
class ConversationSlots:
    """Thông tin cần thiết cho form đặt xe."""

    pickup: str | None = None
    destination: str | None = None
    vehicle_type: str | None = None


@dataclass
class ConversationContext:
    """Trạng thái hội thoại đặt xe sau mỗi lượt chat hoặc voice."""

    session_id: str
    slots: ConversationSlots = field(default_factory=ConversationSlots)
    last_assistant_message: str | None = None
    confirmed: bool = False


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

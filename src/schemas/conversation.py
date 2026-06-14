from dataclasses import dataclass


@dataclass
class ConversationSlots:
    """Thông tin cần thiết cho hội thoại đặt xe."""

    pickup: str | None = None
    destination: str | None = None


@dataclass
class ConversationContext:
    """Context của một hội thoại đặt xe, bao gồm thông tin đã thu thập được và trạng thái xác nhận."""

    session_id: str
    slots: ConversationSlots
    confirmed: bool = False

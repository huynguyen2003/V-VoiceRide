from dataclasses import dataclass

from schemas import ConversationSlots


@dataclass(frozen=True)
class ReplyTemplate:
    message: str
    reply_type: str
    audio_key: str | None = None


MISSING_FIELD_REPLIES = {
    "pickup": ReplyTemplate(
        message="Bạn muốn đón ở đâu?",
        reply_type="ask_missing_field",
        audio_key="ask_pickup",
    ),
    "destination": ReplyTemplate(
        message="Bạn muốn đi đến đâu?",
        reply_type="ask_missing_field",
        audio_key="ask_destination",
    ),
    "vehicle_type": ReplyTemplate(
        message="Bạn muốn đi loại xe nào?",
        reply_type="ask_missing_field",
        audio_key="ask_vehicle_type",
    ),
}


def missing_field_reply(field_name: str) -> ReplyTemplate:
    return MISSING_FIELD_REPLIES[field_name]


def confirmation_message(slots: ConversationSlots) -> str:
    return (
        f"Bạn muốn đặt {slots.vehicle_type} từ {slots.pickup} đến {slots.destination}. "
        "Bạn xác nhận đặt xe chứ?"
    )


def confirmed_message(slots: ConversationSlots) -> str:
    return (
        f"Đã xác nhận đặt {slots.vehicle_type} từ {slots.pickup} đến {slots.destination}. "
        "Đây là booking mock để kiểm thử luồng đặt xe."
    )

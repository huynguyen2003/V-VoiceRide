from dataclasses import dataclass
from typing import Sequence

from schemas import ConversationSlots, MockBooking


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


SLOT_LABELS = {
    "pickup": "điểm đón",
    "destination": "điểm đến",
    "vehicle_type": "loại xe",
}


def missing_field_reply(field_name: str) -> ReplyTemplate:
    return MISSING_FIELD_REPLIES[field_name]


def slot_update_message(changes: Sequence[tuple[str, str]]) -> str:
    if not changes:
        return ""

    update_parts = [
        f"{SLOT_LABELS.get(field_name, field_name)} thành {new_value}"
        for field_name, new_value in changes
    ]
    if len(update_parts) == 1:
        return f"Tôi đã cập nhật {update_parts[0]}."

    return f"Tôi đã cập nhật {', '.join(update_parts[:-1])} và {update_parts[-1]}."


def with_slot_update_message(
    assistant_message: str,
    changes: Sequence[tuple[str, str]],
) -> str:
    update_message = slot_update_message(changes)
    if not update_message:
        return assistant_message
    return f"{update_message} {assistant_message}"


def confirmation_message(slots: ConversationSlots) -> str:
    return (
        f"Bạn muốn đặt {slots.vehicle_type} từ {slots.pickup} đến {slots.destination}. "
        "Bạn xác nhận đặt xe chứ?"
    )


def confirmed_message(booking: MockBooking) -> str:
    return (
        "Booking mock đã được tạo. "
        f"Mã booking: {booking.booking_id}. "
        f"Điểm đón: {booking.pickup}. "
        f"Điểm đến: {booking.destination}. "
        f"Loại xe: {booking.vehicle_type}. "
        f"Trạng thái: {booking.status}."
    )

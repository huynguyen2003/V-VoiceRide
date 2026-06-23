from dataclasses import dataclass
from typing import Sequence

from schemas import ConversationSlots, LocationCandidate, MockBooking

from dialogue.workflows.context import slot_display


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


def clarify_location_message(
    field_name: str,
    original_text: str,
    candidates: Sequence[LocationCandidate],
) -> str:
    label = SLOT_LABELS.get(field_name, field_name)
    candidate_lines = [
        f"{index}. {candidate.display}" for index, candidate in enumerate(candidates, start=1)
    ]
    return (
        f'Tôi tìm thấy vài {label} phù hợp với "{original_text}": '
        f"{'; '.join(candidate_lines)}. Bạn muốn chọn số mấy?"
    )


def invalid_location_choice_message(candidate_count: int) -> str:
    return f"Tôi chưa nhận ra lựa chọn đó. Bạn vui lòng chọn số từ 1 đến {candidate_count}."


def no_location_candidates_message(field_name: str, original_text: str) -> str:
    label = SLOT_LABELS.get(field_name, field_name)
    return f'Tôi chưa tìm thấy {label} phù hợp với "{original_text}". Bạn vui lòng nói rõ hơn.'


def confirmation_message(slots: ConversationSlots) -> str:
    return (
        f"Bạn muốn đặt {slots.vehicle_type} "
        f"từ {slot_display(slots.pickup)} "
        f"đến {slot_display(slots.destination)}. "
        "Bạn xác nhận đặt xe chứ?"
    )


def confirmation_declined_message() -> str:
    return "Bạn muốn thay đổi thông tin nào: điểm đón, điểm đến hay loại xe?"


def confirmed_message(booking: MockBooking) -> str:
    return (
        "Booking mock đã được tạo. "
        f"Mã booking: {booking.booking_id}. "
        f"Điểm đón: {slot_display(booking.pickup)}. "
        f"Điểm đến: {slot_display(booking.destination)}. "
        f"Loại xe: {booking.vehicle_type}. "
        f"Trạng thái: {booking.status}."
    )

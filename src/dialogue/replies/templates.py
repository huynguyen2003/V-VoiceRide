from dataclasses import dataclass
from typing import Sequence

from schemas import (
    ConversationContext,
    ConversationSlots,
    DialogueState,
    LocationCandidate,
    MockBooking,
)

from dialogue.workflows.context import slot_display


@dataclass(frozen=True)
class ReplyTemplate:
    message: str
    reply_type: str
    audio_key: str | None = None


class ReplyCatalog:
    """Centralized Vietnamese copy for dialogue replies."""

    _missing_field_replies = {
        "pickup": ReplyTemplate(
            message="Bạn muốn được đón ở đâu ạ?",
            reply_type="ask_missing_field",
            audio_key="ask_pickup",
        ),
        "destination": ReplyTemplate(
            message="Bạn muốn đi đến đâu ạ?",
            reply_type="ask_missing_field",
            audio_key="ask_destination",
        ),
        "vehicle_type": ReplyTemplate(
            message="Bạn muốn đi bằng loại xe nào ạ?",
            reply_type="ask_missing_field",
            audio_key="ask_vehicle_type",
        ),
    }

    _slot_labels = {
        "pickup": "điểm đón",
        "destination": "điểm đến",
        "vehicle_type": "loại xe",
    }

    def missing_field(self, field_name: str) -> ReplyTemplate:
        return self._missing_field_replies[field_name]

    def slot_update(self, changes: Sequence[tuple[str, str]]) -> str:
        if not changes:
            return ""

        update_parts = [
            f"{self._slot_labels.get(field_name, field_name)} là {new_value}"
            for field_name, new_value in changes
        ]
        if len(update_parts) == 1:
            return f"Mình đã ghi nhận {update_parts[0]}."
        return f"Mình đã ghi nhận {', '.join(update_parts[:-1])} và {update_parts[-1]}."

    def with_slot_update(
        self,
        assistant_message: str,
        changes: Sequence[tuple[str, str]],
    ) -> str:
        update_message = self.slot_update(changes)
        if not update_message:
            return assistant_message
        return f"{update_message} {assistant_message}"

    def clarify_location(
        self,
        field_name: str,
        original_text: str,
        candidates: Sequence[LocationCandidate],
    ) -> str:
        label = self._slot_labels.get(field_name, field_name)
        candidate_lines = [
            f"{index}. {candidate.display}"
            for index, candidate in enumerate(candidates, start=1)
        ]
        return (
            f'Mình tìm thấy vài {label} gần với "{original_text}": '
            f"{'; '.join(candidate_lines)}. Bạn muốn chọn số mấy ạ?"
        )

    def invalid_location_choice(self, candidate_count: int) -> str:
        return (
            "Mình chưa nhận ra lựa chọn đó. "
            f"Bạn vui lòng chọn số từ 1 đến {candidate_count} nhé."
        )

    def no_location_candidates(self, field_name: str, original_text: str) -> str:
        label = self._slot_labels.get(field_name, field_name)
        return (
            f'Mình chưa tìm thấy {label} phù hợp với "{original_text}". '
            "Bạn có thể nói rõ hơn không?"
        )

    def confirmation(self, slots: ConversationSlots) -> str:
        return (
            f"Mình sẽ đặt {slots.vehicle_type} "
            f"từ {slot_display(slots.pickup)} "
            f"đến {slot_display(slots.destination)}. "
            "Bạn xác nhận giúp mình nhé?"
        )

    def confirmation_declined(self) -> str:
        return "Bạn muốn mình sửa thông tin nào: điểm đón, điểm đến hay loại xe?"

    def confirmed(self, booking: MockBooking) -> str:
        return (
            "Mình đã tạo booking thử nghiệm cho bạn. "
            f"Mã booking: {booking.booking_id}. "
            f"Điểm đón: {slot_display(booking.pickup)}. "
            f"Điểm đến: {slot_display(booking.destination)}. "
            f"Loại xe: {booking.vehicle_type}. "
            f"Trạng thái: {booking.status}."
        )

    def readback(self, context: ConversationContext, scope: str | None) -> str:
        if scope == "last_response":
            return self.last_response_readback(context.last_assistant_message)
        if scope == "booking":
            return self.booking_readback(context)
        return self.combined_readback(context)

    def last_response_readback(self, last_assistant_message: str | None) -> str:
        if not last_assistant_message:
            return "Mình chưa có câu trả lời trước đó để đọc lại."
        return last_assistant_message

    def booking_readback(self, context: ConversationContext) -> str:
        if context.booking:
            return (
                "Thông tin booking hiện có: "
                f"Mã booking: {context.booking.booking_id}. "
                f"Điểm đón: {slot_display(context.booking.pickup)}. "
                f"Điểm đến: {slot_display(context.booking.destination)}. "
                f"Loại xe: {context.booking.vehicle_type}. "
                f"Trạng thái: {context.booking.status}."
            )

        pickup = slot_display(context.slots.pickup)
        destination = slot_display(context.slots.destination)
        vehicle_type = context.slots.vehicle_type or ""
        if not any((pickup, destination, vehicle_type)):
            return "Hiện mình chưa có thông tin chuyến đi nào được ghi nhận."

        message = (
            "Thông tin chuyến đi hiện có: "
            f"Điểm đón: {pickup or 'chưa có'}. "
            f"Điểm đến: {destination or 'chưa có'}. "
            f"Loại xe: {vehicle_type or 'chưa có'}. "
            "Trạng thái: chưa xác nhận."
        )
        if pickup and destination and vehicle_type:
            return f"{message} Bạn xác nhận giúp mình nhé?"
        return message

    def combined_readback(self, context: ConversationContext) -> str:
        last_message = context.last_assistant_message
        if last_message and _looks_like_booking_readback(last_message):
            return last_message

        parts = []
        if last_message:
            parts.append(f"Câu trả lời vừa rồi của mình là: {last_message}")
        else:
            parts.append("Mình chưa có câu trả lời trước đó để đọc lại.")
        parts.append(self.booking_readback(context))
        return " ".join(parts)

    def unsupported(self, state: DialogueState, reason: str | None) -> str:
        if state == DialogueState.SELECTING_FIELD_TO_CHANGE:
            return self.confirmation_declined()
        if state == DialogueState.CLARIFYING_LOCATION:
            return (
                "Mình chưa nhận ra lựa chọn địa điểm đó. "
                "Bạn chọn giúp mình một số trong danh sách, hoặc nói lại địa chỉ cụ thể hơn nhé."
            )
        if reason == "location_detail_required":
            return (
                "Bạn vui lòng cung cấp địa chỉ cụ thể hơn nhé. "
                "Hiện tại mình chưa dùng được các vị trí như nhà tôi, công ty tôi hoặc vị trí hiện tại."
            )
        if reason == "greeting":
            return "Xin chào, mình là trợ lý đặt xe. Bạn cần mình hỗ trợ gì ạ?"
        if reason == "booking_intent_missing_details":
            return "Mình có thể hỗ trợ đặt xe cho bạn. Bạn muốn được đón ở đâu ạ?"
        if reason == "out_of_scope":
            return "Hiện tại mình chỉ hỗ trợ đặt xe. Bạn muốn mình đặt xe từ đâu đến đâu ạ?"
        return (
            "Mình chưa hiểu rõ yêu cầu. "
            "Bạn có thể nói điểm đón và điểm đến để mình hỗ trợ đặt xe nhé."
        )


DEFAULT_REPLY_CATALOG = ReplyCatalog()


def missing_field_reply(field_name: str) -> ReplyTemplate:
    return DEFAULT_REPLY_CATALOG.missing_field(field_name)


def slot_update_message(changes: Sequence[tuple[str, str]]) -> str:
    return DEFAULT_REPLY_CATALOG.slot_update(changes)


def with_slot_update_message(
    assistant_message: str,
    changes: Sequence[tuple[str, str]],
) -> str:
    return DEFAULT_REPLY_CATALOG.with_slot_update(assistant_message, changes)


def clarify_location_message(
    field_name: str,
    original_text: str,
    candidates: Sequence[LocationCandidate],
) -> str:
    return DEFAULT_REPLY_CATALOG.clarify_location(field_name, original_text, candidates)


def invalid_location_choice_message(candidate_count: int) -> str:
    return DEFAULT_REPLY_CATALOG.invalid_location_choice(candidate_count)


def no_location_candidates_message(field_name: str, original_text: str) -> str:
    return DEFAULT_REPLY_CATALOG.no_location_candidates(field_name, original_text)


def confirmation_message(slots: ConversationSlots) -> str:
    return DEFAULT_REPLY_CATALOG.confirmation(slots)


def confirmation_declined_message() -> str:
    return DEFAULT_REPLY_CATALOG.confirmation_declined()


def confirmed_message(booking: MockBooking) -> str:
    return DEFAULT_REPLY_CATALOG.confirmed(booking)


def unsupported_message(state: DialogueState, reason: str | None) -> str:
    return DEFAULT_REPLY_CATALOG.unsupported(state, reason)


def _looks_like_booking_readback(message: str) -> bool:
    normalized = " ".join(message.split())
    return normalized.startswith(
        (
            "Mình sẽ đặt ",
            "Mình đã tạo booking thử nghiệm",
            "Thông tin booking hiện có:",
            "Thông tin chuyến đi hiện có:",
        )
    )

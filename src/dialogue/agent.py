from schemas import ConversationReply, ConversationTurn

from .extractors import BookingSlotExtractor
from .templates import (
    confirmed_message,
    confirmation_message,
    missing_field_reply,
    with_slot_update_message,
)
from .context_tools import (
    confirm_booking,
    copy_context,
    detect_booking_slot_changes,
    get_missing_booking_fields,
    update_booking_context,
)


class BookingDialogueAgent:
    """Điều phối các tool nhỏ để xử lý một lượt hội thoại đặt xe."""

    def __init__(self, slot_extractor: BookingSlotExtractor) -> None:
        self._slot_extractor = slot_extractor

    def run(self, turn: ConversationTurn) -> ConversationReply:
        context = copy_context(turn)
        if context.confirmed:
            context.confirmed = False
            context.booking = None

        extracted_slots = self._slot_extractor.extract(turn)
        slot_changes = detect_booking_slot_changes(context, extracted_slots)
        context = update_booking_context(context, extracted_slots)
        missing_fields = get_missing_booking_fields(context)
        update_changes = [(change.field_name, change.new_value) for change in slot_changes]

        if not missing_fields and extracted_slots.wants_confirmation:
            context = confirm_booking(context)
            assistant_message = with_slot_update_message(
                confirmed_message(context.booking),
                update_changes,
            )
            context.last_assistant_message = assistant_message
            return ConversationReply(
                session_id=context.session_id,
                assistant_message=assistant_message,
                context=context,
                missing_fields=[],
                reply_type="booking_confirmed",
                tts_text=assistant_message,
                ready_for_confirmation=True,
                confirmed=True,
            )

        if missing_fields:
            template = missing_field_reply(missing_fields[0])
            assistant_message = with_slot_update_message(template.message, update_changes)
            context.last_assistant_message = assistant_message
            return ConversationReply(
                session_id=context.session_id,
                assistant_message=assistant_message,
                context=context,
                missing_fields=missing_fields,
                reply_type=template.reply_type,
                audio_key=template.audio_key,
                tts_text=assistant_message,
            )

        assistant_message = with_slot_update_message(
            confirmation_message(context.slots),
            update_changes,
        )
        context.last_assistant_message = assistant_message
        return ConversationReply(
            session_id=context.session_id,
            assistant_message=assistant_message,
            context=context,
            missing_fields=[],
            reply_type="confirm_booking_details",
            tts_text=assistant_message,
            ready_for_confirmation=True,
        )

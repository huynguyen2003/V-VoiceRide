from schemas import ConversationReply, DialogueState

from dialogue.workflows.context import get_missing_booking_fields
from dialogue.workflows.result import DialogueExecutionResult

from .templates import (
    confirmed_message,
    confirmation_declined_message,
    confirmation_message,
    missing_field_reply,
    with_slot_update_message,
)


class DialogueReplyBuilder:
    def build(self, result: DialogueExecutionResult) -> ConversationReply:
        context = result.context
        missing_fields = get_missing_booking_fields(context)

        if result.message:
            return self._reply(
                result,
                result.message,
                "clarify_location"
                if result.outcome == "clarify_location"
                else "invalid_action",
                missing_fields,
            )

        if result.outcome == "confirmation_declined":
            return self._reply(
                result,
                confirmation_declined_message(),
                "confirmation_declined",
                [],
            )

        if result.outcome == "booking_confirmed" and context.booking:
            return self._reply(
                result,
                confirmed_message(context.booking),
                "booking_confirmed",
                [],
                ready_for_confirmation=True,
                confirmed=True,
            )

        if missing_fields:
            template = missing_field_reply(missing_fields[0])
            message = with_slot_update_message(template.message, result.slot_changes)
            return self._reply(
                result,
                message,
                template.reply_type,
                missing_fields,
                audio_key=template.audio_key,
            )

        context.state = DialogueState.AWAITING_CONFIRMATION
        context.confirmation_revision = context.draft_revision
        message = with_slot_update_message(
            confirmation_message(context.slots),
            result.slot_changes,
        )
        return self._reply(
            result,
            message,
            "confirm_booking_details",
            [],
            ready_for_confirmation=True,
        )

    def invalid_action(self, result: DialogueExecutionResult) -> ConversationReply:
        if result.message:
            return self.build(result)
        context = result.context
        if context.state == DialogueState.SELECTING_FIELD_TO_CHANGE:
            result.message = confirmation_declined_message()
        elif context.state == DialogueState.CLARIFYING_LOCATION:
            result.message = "Tôi chưa nhận ra lựa chọn địa điểm đó. Bạn vui lòng thử lại."
        else:
            result.message = "Tôi chưa hiểu yêu cầu. Bạn vui lòng nói rõ hơn."
        return self.build(result)

    @staticmethod
    def _reply(
        result: DialogueExecutionResult,
        message: str,
        reply_type: str,
        missing_fields: list[str],
        *,
        audio_key: str | None = None,
        ready_for_confirmation: bool = False,
        confirmed: bool = False,
    ) -> ConversationReply:
        context = result.context
        context.last_assistant_message = message
        return ConversationReply(
            session_id=context.session_id,
            assistant_message=message,
            context=context,
            missing_fields=missing_fields,
            reply_type=reply_type,
            audio_key=audio_key,
            tts_text=message,
            ready_for_confirmation=ready_for_confirmation,
            confirmed=confirmed,
        )

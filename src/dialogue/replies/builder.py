from schemas import ConversationContext, ConversationReply, DialogueState

from dialogue.workflows.context import get_missing_booking_fields
from dialogue.workflows.result import DialogueExecutionResult

from .templates import ReplyCatalog


class DialogueReplyBuilder:
    def __init__(self, catalog: ReplyCatalog | None = None) -> None:
        self._catalog = catalog or ReplyCatalog()

    def build(self, result: DialogueExecutionResult) -> ConversationReply:
        context = result.context
        missing_fields = get_missing_booking_fields(context)

        if result.outcome == "readback":
            self._refresh_confirmation_readback(result)
            return self._reply(
                result,
                self._catalog.readback(context, result.reason),
                "readback",
                missing_fields,
                ready_for_confirmation=_is_ready_for_confirmation(context),
                confirmed=False,
                remember=False,
            )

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
                self._catalog.confirmation_declined(),
                "confirmation_declined",
                [],
            )

        if result.outcome == "booking_confirmed" and context.booking:
            return self._reply(
                result,
                self._catalog.confirmed(context.booking),
                "booking_confirmed",
                [],
                ready_for_confirmation=True,
                confirmed=True,
            )

        if missing_fields:
            template = self._catalog.missing_field(missing_fields[0])
            message = self._catalog.with_slot_update(template.message, result.slot_changes)
            return self._reply(
                result,
                message,
                template.reply_type,
                missing_fields,
                audio_key=template.audio_key,
            )

        context.state = DialogueState.AWAITING_CONFIRMATION
        context.confirmation_revision = context.draft_revision
        message = self._catalog.with_slot_update(
            self._catalog.confirmation(context.slots),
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

        result.message = self._catalog.unsupported(result.context.state, result.reason)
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
        remember: bool = True,
    ) -> ConversationReply:
        context = result.context
        if remember:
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

    @staticmethod
    def _refresh_confirmation_readback(result: DialogueExecutionResult) -> None:
        context = result.context
        if result.reason == "last_response":
            return
        if context.confirmed or context.booking:
            return
        if get_missing_booking_fields(context):
            return
        context.state = DialogueState.AWAITING_CONFIRMATION
        context.confirmation_revision = context.draft_revision


def _is_ready_for_confirmation(context: ConversationContext) -> bool:
    return (
        context.state == DialogueState.AWAITING_CONFIRMATION
        and not get_missing_booking_fields(context)
        and not context.confirmed
    )

from uuid import uuid4

from schemas import ConversationContext, DialogueState, MockBooking

from dialogue.actions.models import ChangeBookingFieldAction

from .context import get_missing_booking_fields, mark_draft_changed
from .result import DialogueExecutionResult


class ConfirmationWorkflow:
    def change_field(
        self,
        action: ChangeBookingFieldAction,
        context: ConversationContext,
    ) -> DialogueExecutionResult:
        setattr(context.slots, action.field_name, None)
        context.pending_location = None
        context.deferred_locations = []
        mark_draft_changed(context)
        context.state = DialogueState.COLLECTING_DETAILS
        return DialogueExecutionResult(context=context)

    def confirm(self, context: ConversationContext) -> DialogueExecutionResult:
        missing_fields = get_missing_booking_fields(context)
        if missing_fields:
            raise ValueError("Cannot create booking before all required fields are provided.")
        if (
            context.confirmation_revision is not None
            and context.confirmation_revision != context.draft_revision
        ):
            raise ValueError("Cannot create booking from a stale confirmation.")
        if not context.booking:
            context.booking = MockBooking(
                booking_id=f"BK-{uuid4().hex[:8].upper()}",
                pickup=context.slots.pickup or "",
                destination=context.slots.destination or "",
                vehicle_type=context.slots.vehicle_type or "",
            )
        context.confirmed = True
        context.state = DialogueState.BOOKING_CONFIRMED
        return DialogueExecutionResult(context=context, outcome="booking_confirmed")

    def reject(self, context: ConversationContext) -> DialogueExecutionResult:
        context.confirmed = False
        context.booking = None
        context.confirmation_revision = None
        context.state = DialogueState.SELECTING_FIELD_TO_CHANGE
        return DialogueExecutionResult(context=context, outcome="confirmation_declined")

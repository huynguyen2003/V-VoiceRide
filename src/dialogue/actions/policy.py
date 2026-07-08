from schemas import ConversationContext, DialogueState

from .models import DialogueAction, UnsupportedAction

_UPDATE_ACTIONS = {
    "update_booking_slots",
    "update_pickup",
    "update_destination",
    "update_vehicle_type",
}
_READBACK_ACTION = {"readback"}

ALLOWED_ACTIONS: dict[DialogueState, set[str]] = {
    DialogueState.COLLECTING_DETAILS: _UPDATE_ACTIONS
    | _READBACK_ACTION
    | {"start_booking", "unsupported"},
    DialogueState.CLARIFYING_LOCATION: {
        "select_location",
        "refine_location",
        "readback",
        "unsupported",
    },
    DialogueState.AWAITING_CONFIRMATION: _UPDATE_ACTIONS
    | _READBACK_ACTION
    | {
        "confirm_booking",
        "reject_confirmation",
        "change_booking_field",
        "unsupported",
    },
    DialogueState.SELECTING_FIELD_TO_CHANGE: _UPDATE_ACTIONS
    | _READBACK_ACTION
    | {
        "change_booking_field",
        "unsupported",
    },
    DialogueState.BOOKING_CONFIRMED: _UPDATE_ACTIONS
    | _READBACK_ACTION
    | {
        "confirm_booking",
        "change_booking_field",
        "unsupported",
    },
}


class DialogueActionPolicy:
    def is_allowed(self, action: DialogueAction, context: ConversationContext) -> bool:
        if action.action not in ALLOWED_ACTIONS[context.state]:
            return False
        if isinstance(action, UnsupportedAction):
            return _is_supported_unsupported_reason(action.reason, context.state)
        if action.action == "select_location":
            return (
                context.pending_location is not None
                and action.candidate_number <= len(context.pending_location.candidates)
            )
        if action.action == "refine_location":
            return context.pending_location is not None
        if action.action == "confirm_booking":
            if context.state == DialogueState.BOOKING_CONFIRMED and context.booking:
                return True
            return context.confirmation_revision == context.draft_revision
        return True


def _is_supported_unsupported_reason(reason: str, state: DialogueState) -> bool:
    if reason in {"greeting", "booking_intent_missing_details"}:
        return state == DialogueState.COLLECTING_DETAILS
    return True

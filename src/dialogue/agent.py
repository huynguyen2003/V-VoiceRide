import logging
from time import perf_counter

from core import log_event, record_metric
from schemas import ConversationContext, ConversationReply, ConversationTurn, DialogueState

from .actions import (
    DialogueActionExecutor,
    DialogueActionPolicy,
    DialogueActionSelector,
)
from .locations import LocationResolver
from .replies import DialogueReplyBuilder
from .workflows import DialogueExecutionResult, copy_context

logger = logging.getLogger(__name__)


class BookingDialogueAgent:
    """Coordinate action selection, policy, deterministic execution and replies."""

    def __init__(
        self,
        selector: DialogueActionSelector,
        location_resolver: LocationResolver | None = None,
        *,
        policy: DialogueActionPolicy | None = None,
        executor: DialogueActionExecutor | None = None,
        reply_builder: DialogueReplyBuilder | None = None,
    ) -> None:
        self._selector = selector
        self._policy = policy or DialogueActionPolicy()
        self._executor = executor or DialogueActionExecutor(location_resolver)
        self._reply_builder = reply_builder or DialogueReplyBuilder()

    def run(self, turn: ConversationTurn) -> ConversationReply:
        started_at = perf_counter()
        context = copy_context(turn)
        state_before = context.state
        action_mapping_started_at = perf_counter()
        action = self._selector.select(turn, context)
        action_mapping_ms = _elapsed_ms(action_mapping_started_at)
        policy_started_at = perf_counter()
        allowed = self._policy.is_allowed(action, context)
        policy_validation_ms = _elapsed_ms(policy_started_at)

        if not allowed:
            result = DialogueExecutionResult(context=context, outcome="invalid_action")
            reply_started_at = perf_counter()
            reply = self._reply_builder.invalid_action(
                result
            )
            reply_build_ms = _elapsed_ms(reply_started_at)
            _log_decision(context, state_before, action.action, allowed, result)
            _record_dialogue_completed(
                context=context,
                state_before=state_before,
                proposed_action=action.action,
                allowed=allowed,
                result=result,
                action_mapping_ms=action_mapping_ms,
                policy_validation_ms=policy_validation_ms,
                state_transition_ms=0,
                reply_build_ms=reply_build_ms,
                started_at=started_at,
            )
            return reply

        transition_started_at = perf_counter()
        result = self._executor.execute(action, context)
        state_transition_ms = _elapsed_ms(transition_started_at)
        reply_started_at = perf_counter()
        if result.outcome == "invalid_action":
            reply = self._reply_builder.invalid_action(result)
        else:
            reply = self._reply_builder.build(result)
        reply_build_ms = _elapsed_ms(reply_started_at)
        _log_decision(context, state_before, action.action, allowed, result)
        _record_dialogue_completed(
            context=context,
            state_before=state_before,
            proposed_action=action.action,
            allowed=allowed,
            result=result,
            action_mapping_ms=action_mapping_ms,
            policy_validation_ms=policy_validation_ms,
            state_transition_ms=state_transition_ms,
            reply_build_ms=reply_build_ms,
            started_at=started_at,
        )
        return reply


def _log_decision(
    context: ConversationContext,
    state_before: DialogueState,
    proposed_action: str,
    allowed: bool,
    result: DialogueExecutionResult,
) -> None:
    booking_id = context.booking.booking_id if context.booking else None
    log_event(
        logger,
        "dialogue_action_decision",
        "Dialogue action decision",
        session_id=context.session_id,
        state_before=state_before.value,
        proposed_action=proposed_action,
        allowed=allowed,
        outcome=result.outcome,
        state_after=context.state.value,
        draft_revision=context.draft_revision,
        confirmation_revision=context.confirmation_revision,
        slot_changes=result.slot_changes,
        booking_id=booking_id,
    )


def _record_dialogue_completed(
    *,
    context: ConversationContext,
    state_before: DialogueState,
    proposed_action: str,
    allowed: bool,
    result: DialogueExecutionResult,
    action_mapping_ms: int,
    policy_validation_ms: int,
    state_transition_ms: int,
    reply_build_ms: int,
    started_at: float,
) -> None:
    booking_id = context.booking.booking_id if context.booking else None
    fields = {
        "module": "dialogue",
        "session_id": context.session_id,
        "dialogue_total_ms": _elapsed_ms(started_at),
        "action_mapping_ms": action_mapping_ms,
        "policy_validation_ms": policy_validation_ms,
        "state_transition_ms": state_transition_ms,
        "reply_build_ms": reply_build_ms,
        "state_before": state_before.value,
        "state_after": context.state.value,
        "proposed_action": proposed_action,
        "allowed": allowed,
        "outcome": result.outcome,
        "slot_changes": result.slot_changes,
        "confirmation_detected": proposed_action == "confirm_booking",
        "booking_attempted": proposed_action == "confirm_booking",
        "booking_created": bool(context.confirmed and context.booking),
        "booking_id": booking_id,
    }
    record_metric("dialogue_turn_completed", **fields)


def _elapsed_ms(started_at: float) -> int:
    return round((perf_counter() - started_at) * 1000)

import logging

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
        context = copy_context(turn)
        state_before = context.state
        action = self._selector.select(turn, context)
        allowed = self._policy.is_allowed(action, context)

        if not allowed:
            reply = self._reply_builder.invalid_action(
                DialogueExecutionResult(context=context, outcome="invalid_action")
            )
            _log_decision(context, state_before, action.action, allowed)
            return reply

        result = self._executor.execute(action, context)
        if result.outcome == "invalid_action":
            reply = self._reply_builder.invalid_action(result)
        else:
            reply = self._reply_builder.build(result)
        _log_decision(context, state_before, action.action, allowed)
        return reply


def _log_decision(
    context: ConversationContext,
    state_before: DialogueState,
    proposed_action: str,
    allowed: bool,
) -> None:
    logger.info(
        "Dialogue action decision",
        extra={
            "session_id": context.session_id,
            "state_before": state_before.value,
            "proposed_action": proposed_action,
            "allowed": allowed,
            "state_after": context.state.value,
            "draft_revision": context.draft_revision,
            "confirmation_revision": context.confirmation_revision,
        },
    )

from dialogue.actions import (
    ConfirmBookingAction,
    DialogueActionPolicy,
    ReadbackAction,
    SelectLocationAction,
    UnsupportedAction,
)
from schemas import ConversationContext, DialogueState


def test_policy_rejects_location_selection_without_pending_location() -> None:
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.CLARIFYING_LOCATION,
    )

    assert not DialogueActionPolicy().is_allowed(
        SelectLocationAction(candidate_number=1),
        context,
    )


def test_policy_rejects_stale_confirmation_revision() -> None:
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.AWAITING_CONFIRMATION,
        draft_revision=3,
        confirmation_revision=2,
    )

    assert not DialogueActionPolicy().is_allowed(ConfirmBookingAction(), context)


def test_policy_allows_matching_confirmation_revision() -> None:
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.AWAITING_CONFIRMATION,
        draft_revision=3,
        confirmation_revision=3,
    )

    assert DialogueActionPolicy().is_allowed(ConfirmBookingAction(), context)


def test_policy_rejects_greeting_while_clarifying_location() -> None:
    context = ConversationContext(
        session_id="session-1",
        state=DialogueState.CLARIFYING_LOCATION,
    )

    assert not DialogueActionPolicy().is_allowed(
        UnsupportedAction(reason="greeting"),
        context,
    )


def test_policy_allows_readback_in_all_dialogue_states() -> None:
    policy = DialogueActionPolicy()

    for state in DialogueState:
        context = ConversationContext(session_id="session-1", state=state)

        assert policy.is_allowed(ReadbackAction(scope="both"), context)

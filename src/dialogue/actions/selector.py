from dataclasses import asdict
from typing import Any, Protocol

from llm import LLMProvider, create_llm_provider
from pydantic import TypeAdapter, ValidationError
from prompts import DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT
from schemas import ConversationContext, ConversationTurn

from dialogue.workflows.context import slot_display

from .models import (
    DialogueAction,
    DialogueActionEnvelope,
    UnsupportedAction,
)


class DialogueActionSelector(Protocol):
    def select(
        self,
        turn: ConversationTurn,
        context: ConversationContext,
    ) -> DialogueAction:
        """Interpret one user turn as one typed dialogue action."""


class LLMDialogueActionSelector:
    def __init__(self, llm_provider: LLMProvider | None = None) -> None:
        self._llm_provider = llm_provider or create_llm_provider()

    def select(
        self,
        turn: ConversationTurn,
        context: ConversationContext,
    ) -> DialogueAction:
        data = self._llm_provider.generate_json(
            system_prompt=DIALOGUE_ACTION_SELECTION_SYSTEM_PROMPT,
            user_payload=_user_payload(turn, context),
            response_schema=_ACTION_ADAPTER.json_schema(),
        )
        return action_from_data(data)


def _user_payload(
    turn: ConversationTurn,
    context: ConversationContext,
) -> dict[str, Any]:
    pending_location = None
    if context.pending_location:
        pending_location = {
            "field_name": context.pending_location.field_name,
            "original_text": context.pending_location.original_text,
            "candidates": [
                {
                    "candidate_number": index,
                    **asdict(candidate),
                }
                for index, candidate in enumerate(
                    context.pending_location.candidates,
                    start=1,
                )
            ],
        }
    return {
        "dialogue_state": context.state.value,
        "current_slots": {
            "pickup": slot_display(context.slots.pickup) or None,
            "destination": slot_display(context.slots.destination) or None,
            "vehicle_type": context.slots.vehicle_type,
        },
        "pending_location": pending_location,
        "last_assistant_message": context.last_assistant_message,
        "draft_revision": context.draft_revision,
        "confirmation_revision": context.confirmation_revision,
        "user_message": turn.message,
    }


_ACTION_ADAPTER = TypeAdapter(DialogueActionEnvelope)


def action_from_data(data: dict[str, Any]) -> DialogueAction:
    try:
        envelope = _ACTION_ADAPTER.validate_python(data)
    except ValidationError:
        return UnsupportedAction(reason="invalid_action_schema")
    return envelope.result

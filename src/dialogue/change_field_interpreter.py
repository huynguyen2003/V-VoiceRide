from dataclasses import dataclass
from typing import Any, Literal, Protocol

from llm import LLMProvider, create_llm_provider
from prompts import CHANGE_FIELD_SELECTION_SYSTEM_PROMPT

ChangeFieldSelectionAction = Literal["select_field", "new_value", "unknown"]
ChangeFieldName = Literal["pickup", "destination", "vehicle_type"]

VALID_FIELD_NAMES = {"pickup", "destination", "vehicle_type"}


@dataclass(frozen=True)
class ChangeFieldSelectionReply:
    action: ChangeFieldSelectionAction
    field_name: ChangeFieldName | None = None


class ChangeFieldSelectionInterpreter(Protocol):
    def interpret(self, user_message: str) -> ChangeFieldSelectionReply:
        """Classify which booking field the user wants to change."""


class LLMChangeFieldSelectionInterpreter:
    def __init__(self, llm_provider: LLMProvider | None = None) -> None:
        self._llm_provider = llm_provider or create_llm_provider()

    def interpret(self, user_message: str) -> ChangeFieldSelectionReply:
        data = self._llm_provider.generate_json(
            system_prompt=CHANGE_FIELD_SELECTION_SYSTEM_PROMPT,
            user_payload={"user_message": user_message},
        )
        return _reply_from_data(data)


def _reply_from_data(data: dict[str, Any]) -> ChangeFieldSelectionReply:
    action = data.get("action")
    field_name = data.get("field_name")
    if action in {"select_field", "new_value"} and field_name in VALID_FIELD_NAMES:
        return ChangeFieldSelectionReply(action=action, field_name=field_name)
    return ChangeFieldSelectionReply(action="unknown")

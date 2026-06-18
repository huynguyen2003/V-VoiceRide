from dataclasses import dataclass
from typing import Any, Literal, Protocol

from llm import LLMProvider, create_llm_provider
from prompts import PENDING_LOCATION_REPLY_SYSTEM_PROMPT
from schemas import LocationCandidate, PendingLocationResolution

PendingLocationAction = Literal["select", "refine", "unknown"]


@dataclass(frozen=True)
class PendingLocationReply:
    action: PendingLocationAction
    selected_index: int | None = None
    refined_text: str | None = None


class PendingLocationReplyInterpreter(Protocol):
    def interpret(
        self,
        user_message: str,
        pending_location: PendingLocationResolution,
    ) -> PendingLocationReply:
        """Classify the user's answer to a pending location choice."""


class LLMPendingLocationReplyInterpreter:
    def __init__(self, llm_provider: LLMProvider | None = None) -> None:
        self._llm_provider = llm_provider or create_llm_provider()

    def interpret(
        self,
        user_message: str,
        pending_location: PendingLocationResolution,
    ) -> PendingLocationReply:
        data = self._llm_provider.generate_json(
            system_prompt=PENDING_LOCATION_REPLY_SYSTEM_PROMPT,
            user_payload={
                "field_name": pending_location.field_name,
                "original_text": pending_location.original_text,
                "candidates": [
                    _candidate_payload(index, candidate)
                    for index, candidate in enumerate(pending_location.candidates)
                ],
                "user_message": user_message,
            },
        )
        return _reply_from_data(data, len(pending_location.candidates))


def _candidate_payload(index: int, candidate: LocationCandidate) -> dict[str, object]:
    return {
        "index": index,
        "display_number": index + 1,
        "name": candidate.name,
        "display": candidate.display,
        "address": candidate.address,
    }


def _reply_from_data(data: dict[str, Any], candidate_count: int) -> PendingLocationReply:
    action = data.get("action")
    if action == "select":
        selected_index = _optional_display_number(
            data.get("selected_number"),
            candidate_count,
        )
        if selected_index is None:
            selected_index = _optional_index(data.get("selected_index"), candidate_count)
        if selected_index is not None:
            return PendingLocationReply(action="select", selected_index=selected_index)
    if action == "refine":
        refined_text = _optional_string(data.get("refined_text"))
        if refined_text:
            return PendingLocationReply(action="refine", refined_text=refined_text)
    return PendingLocationReply(action="unknown")


def _optional_display_number(value: Any, candidate_count: int) -> int | None:
    if not isinstance(value, int):
        return None
    selected_index = value - 1
    if 0 <= selected_index < candidate_count:
        return selected_index
    return None


def _optional_index(value: Any, candidate_count: int) -> int | None:
    if not isinstance(value, int):
        return None
    if 0 <= value < candidate_count:
        return value
    return None


def _optional_string(value: Any) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None

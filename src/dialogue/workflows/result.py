from dataclasses import dataclass, field
from typing import Literal

from schemas import ConversationContext

ExecutionOutcome = Literal[
    "context_updated",
    "confirmation_declined",
    "booking_confirmed",
    "clarify_location",
    "invalid_action",
    "readback",
]


@dataclass
class DialogueExecutionResult:
    context: ConversationContext
    outcome: ExecutionOutcome = "context_updated"
    slot_changes: list[tuple[str, str]] = field(default_factory=list)
    message: str | None = None
    reason: str | None = None

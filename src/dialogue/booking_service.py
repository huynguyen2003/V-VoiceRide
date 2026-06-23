from schemas import ConversationReply, ConversationTurn

from .actions import LLMDialogueActionSelector
from .agent import BookingDialogueAgent
from .base import BookingDialogueService
from .locations import create_location_resolver


class AgentBookingDialogueService(BookingDialogueService):
    def __init__(self, agent: BookingDialogueAgent | None = None) -> None:
        self._agent = agent or BookingDialogueAgent(
            LLMDialogueActionSelector(),
            create_location_resolver(),
        )

    def handle_turn(self, turn: ConversationTurn) -> ConversationReply:
        return self._agent.run(turn)

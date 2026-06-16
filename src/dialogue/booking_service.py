from schemas import ConversationReply, ConversationTurn

from .agent import BookingDialogueAgent
from .base import BookingDialogueService
from .extractors import LLMBookingSlotExtractor


class AgentBookingDialogueService(BookingDialogueService):
    def __init__(self, agent: BookingDialogueAgent | None = None) -> None:
        self._agent = agent or BookingDialogueAgent(LLMBookingSlotExtractor())

    def handle_turn(self, turn: ConversationTurn) -> ConversationReply:
        return self._agent.run(turn)

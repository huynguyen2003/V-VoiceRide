from schemas import ConversationReply, ConversationTurn

from .agent import BookingDialogueAgent
from .base import BookingDialogueService
from .change_field_interpreter import LLMChangeFieldSelectionInterpreter
from .extractors import LLMBookingSlotExtractor
from .locations import create_location_resolver
from .location_reply_interpreter import LLMPendingLocationReplyInterpreter


class AgentBookingDialogueService(BookingDialogueService):
    def __init__(self, agent: BookingDialogueAgent | None = None) -> None:
        self._agent = agent or BookingDialogueAgent(
            LLMBookingSlotExtractor(),
            create_location_resolver(),
            LLMPendingLocationReplyInterpreter(),
            LLMChangeFieldSelectionInterpreter(),
        )

    def handle_turn(self, turn: ConversationTurn) -> ConversationReply:
        return self._agent.run(turn)

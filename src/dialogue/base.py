from abc import ABC, abstractmethod

from schemas import ConversationReply, ConversationTurn


class BookingDialogueService(ABC):
    """Interface chung cho xử lý hội thoại đặt xe."""

    @abstractmethod
    def handle_turn(self, turn: ConversationTurn) -> ConversationReply:
        """Xử lý một lượt người dùng nói hoặc chat."""

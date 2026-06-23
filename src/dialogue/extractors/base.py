from abc import ABC, abstractmethod

from schemas import ConversationTurn

from dialogue.context_tools import ExtractedBookingSlots


class BookingSlotExtractor(ABC):
    """Interface trích xuất slot đặt xe từ câu người dùng."""

    @abstractmethod
    def extract(self, turn: ConversationTurn) -> ExtractedBookingSlots:
        """Trả về slot mới và intent xác nhận nếu có."""

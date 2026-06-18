from abc import ABC, abstractmethod

from schemas import SpeechAudio, SpeechText


class SpeechToTextService(ABC):
    """Interface chung cho các provider STT."""

    @abstractmethod
    def transcribe(self, speech_audio: SpeechAudio) -> SpeechText:
        """Chuyển audio thành text."""

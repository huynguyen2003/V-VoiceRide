from abc import ABC, abstractmethod

from schemas import SpeechAudio, SpeechText


class TextToSpeechService(ABC):
    """Interface chung cho các provider TTS."""

    @abstractmethod
    def synthesize(self, speech_text: SpeechText) -> SpeechAudio:
        """Chuyển text thành audio."""

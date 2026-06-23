from schemas import SpeechAudio, SpeechText

from .base import TextToSpeechService


class FPTAITextToSpeechService(TextToSpeechService):
    def synthesize(self, speech_text: SpeechText) -> SpeechAudio:
        raise NotImplementedError("FPT.AI TTS chưa được triển khai.")

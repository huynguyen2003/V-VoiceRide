from schemas import SpeechAudio, SpeechText

from .base import SpeechToTextService


class ZipformerSpeechToTextService(SpeechToTextService):
    def transcribe(self, speech_audio: SpeechAudio) -> SpeechText:
        raise NotImplementedError("Zipformer STT chưa được triển khai.")

from schemas import SpeechAudio, SpeechText

from .base import TextToSpeechService


class MockTextToSpeechService(TextToSpeechService):
    def __init__(self, audio_base64: str = "mock-audio-base64") -> None:
        self._audio_base64 = audio_base64

    def synthesize(self, speech_text: SpeechText) -> SpeechAudio:
        return SpeechAudio(
            session_id=speech_text.session_id,
            audio_base64=self._audio_base64,
            mime_type="audio/mpeg",
            language=speech_text.language,
        )

from schemas import SpeechAudio, SpeechText

from .base import SpeechToTextService


class MockSpeechToTextService(SpeechToTextService):
    def __init__(self, transcript: str = "Đây là transcript mẫu.") -> None:
        self._transcript = transcript

    def transcribe(self, speech_audio: SpeechAudio) -> SpeechText:
        return SpeechText(
            session_id=speech_audio.session_id,
            text=self._transcript,
            language=speech_audio.language,
            speaker="user",
            provider="mock",
            latency_ms=0,
        )

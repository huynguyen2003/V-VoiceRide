import os

from .speech_to_text import MockSpeechToTextService, OpenAISpeechToTextService
from .speech_to_text import SpeechToTextService, ZipformerSpeechToTextService
from .text_to_speech import FPTAITextToSpeechService, MockTextToSpeechService
from .text_to_speech import OpenAITextToSpeechService, TextToSpeechService


def create_speech_to_text_service() -> SpeechToTextService:
    provider = os.getenv("STT_PROVIDER", "zipformer").lower()
    if provider == "mock":
        return MockSpeechToTextService()
    if provider == "openai":
        return OpenAISpeechToTextService()
    if provider == "zipformer":
        return ZipformerSpeechToTextService()

    raise ValueError(f"STT_PROVIDER không được hỗ trợ: {provider}")


def create_text_to_speech_service() -> TextToSpeechService:
    provider = os.getenv("TTS_PROVIDER", "openai").lower()
    if provider == "mock":
        return MockTextToSpeechService()
    if provider == "openai":
        return OpenAITextToSpeechService()
    if provider == "fpt_ai":
        return FPTAITextToSpeechService()

    raise ValueError(f"TTS_PROVIDER không được hỗ trợ: {provider}")

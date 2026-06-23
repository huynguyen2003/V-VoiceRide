from __future__ import annotations

import base64
import os
from typing import Any

from schemas import SpeechAudio, SpeechText

from .base import TextToSpeechService


class OpenAITextToSpeechService(TextToSpeechService):
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        voice: str | None = None,
        response_format: str = "mp3",
    ) -> None:
        self._api_key = api_key or os.getenv("OPENAI_API_KEY")
        self._model = model or os.getenv("OPENAI_TTS_MODEL", "gpt-4o-mini-tts")
        self._voice = voice or os.getenv("OPENAI_TTS_VOICE", "alloy")
        self._response_format = response_format

    def synthesize(self, speech_text: SpeechText) -> SpeechAudio:
        if not self._api_key:
            raise ValueError("OPENAI_API_KEY chưa được cấu hình.")

        client = _create_openai_client(self._api_key)
        response = client.audio.speech.create(
            model=self._model,
            voice=self._voice,
            input=speech_text.text,
            response_format=self._response_format,
        )
        audio_bytes = _read_binary_response(response)

        return SpeechAudio(
            session_id=speech_text.session_id,
            audio_base64=base64.b64encode(audio_bytes).decode("utf-8"),
            mime_type=_mime_type_for_response_format(self._response_format),
            language=speech_text.language,
        )


def _create_openai_client(api_key: str) -> Any:
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("Thiếu package openai. Hãy cài dependencies trước.") from exc

    return OpenAI(api_key=api_key)


def _read_binary_response(response: Any) -> bytes:
    if hasattr(response, "read"):
        return response.read()

    content = getattr(response, "content", None)
    if isinstance(content, bytes):
        return content

    raise RuntimeError("Không đọc được audio bytes từ phản hồi TTS.")


def _mime_type_for_response_format(response_format: str) -> str:
    mime_type_by_format = {
        "mp3": "audio/mpeg",
        "wav": "audio/wav",
        "opus": "audio/opus",
        "aac": "audio/aac",
        "flac": "audio/flac",
        "pcm": "audio/pcm",
    }
    return mime_type_by_format.get(response_format, "audio/mpeg")

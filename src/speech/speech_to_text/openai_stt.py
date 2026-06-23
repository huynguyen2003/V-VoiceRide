from __future__ import annotations

import base64
import os
import time
from pathlib import Path
from typing import Any

from schemas import SpeechAudio, SpeechText

from .base import SpeechToTextService


class OpenAISpeechToTextService(SpeechToTextService):
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        self._api_key = api_key or os.getenv("OPENAI_API_KEY")
        self._model = model or os.getenv("OPENAI_STT_MODEL", "gpt-4o-mini-transcribe")

    def transcribe(self, speech_audio: SpeechAudio) -> SpeechText:
        if not self._api_key:
            raise ValueError("OPENAI_API_KEY chưa được cấu hình.")

        client = _create_openai_client(self._api_key)
        audio_bytes = _read_audio_bytes(speech_audio)
        filename = _filename_for_mime_type(speech_audio.mime_type)

        start = time.perf_counter()
        response = client.audio.transcriptions.create(
            model=self._model,
            file=(filename, audio_bytes, speech_audio.mime_type),
            language=speech_audio.language,
        )
        latency_ms = round((time.perf_counter() - start) * 1000)

        return SpeechText(
            session_id=speech_audio.session_id,
            text=response.text,
            language=speech_audio.language,
            speaker="user",
            provider="openai",
            latency_ms=latency_ms,
        )


def _create_openai_client(api_key: str) -> Any:
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("Thiếu package openai. Hãy cài dependencies trước.") from exc

    return OpenAI(api_key=api_key)


def _read_audio_bytes(speech_audio: SpeechAudio) -> bytes:
    if speech_audio.audio_base64:
        return base64.b64decode(speech_audio.audio_base64)

    if speech_audio.audio_path:
        return Path(speech_audio.audio_path).read_bytes()

    raise ValueError("SpeechAudio cần có audio_base64 hoặc audio_path.")


def _filename_for_mime_type(mime_type: str) -> str:
    extension_by_mime_type = {
        "audio/mpeg": "mp3",
        "audio/mp3": "mp3",
        "audio/mp4": "mp4",
        "audio/ogg": "ogg",
        "audio/wav": "wav",
        "audio/webm": "webm",
    }
    extension = extension_by_mime_type.get(mime_type, "webm")
    return f"speech-input.{extension}"

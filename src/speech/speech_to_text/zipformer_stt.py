from __future__ import annotations

import time

from schemas import SpeechAudio, SpeechText

from .base import SpeechToTextService
from .zipformer import ZipformerRecognizer, ZipformerSpeechToTextError, load_zipformer_config
from .zipformer.audio import read_audio_bytes


class ZipformerSpeechToTextService(SpeechToTextService):
    def __init__(
        self,
        model_dir: str | None = None,
        ffmpeg_path: str | None = None,
        timeout_seconds: int | None = None,
        max_audio_bytes: int | None = None,
    ) -> None:
        self._config = load_zipformer_config(
            model_dir=model_dir,
            ffmpeg_path=ffmpeg_path,
            timeout_seconds=timeout_seconds,
            max_audio_bytes=max_audio_bytes,
        )
        self._recognizer = ZipformerRecognizer(self._config)

    def transcribe(self, speech_audio: SpeechAudio) -> SpeechText:
        audio_bytes = read_audio_bytes(speech_audio)
        if not audio_bytes:
            raise ZipformerSpeechToTextError("Audio is empty.")
        if len(audio_bytes) > self._config.max_audio_bytes:
            raise ZipformerSpeechToTextError("Audio exceeds STT_MAX_AUDIO_BYTES.")

        start = time.perf_counter()
        transcript = self._recognizer.transcribe(audio_bytes, speech_audio.mime_type).lower()
        latency_ms = round((time.perf_counter() - start) * 1000)

        return SpeechText(
            session_id=speech_audio.session_id,
            text=transcript,
            language=speech_audio.language,
            speaker="user",
            provider="zipformer-30m",
            latency_ms=latency_ms,
        )

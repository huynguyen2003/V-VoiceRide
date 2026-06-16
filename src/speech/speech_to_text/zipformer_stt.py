from __future__ import annotations

import base64
import os
import shutil
import subprocess
import tempfile
import time
import wave
from array import array
from pathlib import Path
from typing import Any

import numpy as np

from schemas import SpeechAudio, SpeechText

from .base import SpeechToTextService


class ZipformerSpeechToTextError(RuntimeError):
    """Provider error safe to surface through the API response."""


class ZipformerSpeechToTextService(SpeechToTextService):
    def __init__(
        self,
        model_dir: str | None = None,
        ffmpeg_path: str | None = None,
        timeout_seconds: int | None = None,
        max_audio_bytes: int | None = None,
    ) -> None:
        self._model_dir = Path(
            model_dir or os.getenv("STT_ZIPFORMER_MODEL_DIR", "eval/stt/models/zipformer-30m")
        )
        self._ffmpeg_path = ffmpeg_path or os.getenv("STT_FFMPEG_PATH", "imageio")
        self._timeout_seconds = timeout_seconds or int(os.getenv("STT_TIMEOUT_SECONDS", "30"))
        self._max_audio_bytes = max_audio_bytes or int(
            os.getenv("STT_MAX_AUDIO_BYTES", str(10 * 1024 * 1024))
        )
        self._recognizer: Any | None = None

    def transcribe(self, speech_audio: SpeechAudio) -> SpeechText:
        audio_bytes = _read_audio_bytes(speech_audio)
        if not audio_bytes:
            raise ZipformerSpeechToTextError("Audio is empty.")
        if len(audio_bytes) > self._max_audio_bytes:
            raise ZipformerSpeechToTextError("Audio exceeds STT_MAX_AUDIO_BYTES.")

        start = time.perf_counter()
        transcript = self._transcribe_bytes(audio_bytes, speech_audio.mime_type)
        latency_ms = round((time.perf_counter() - start) * 1000)

        return SpeechText(
            session_id=speech_audio.session_id,
            text=transcript,
            language=speech_audio.language,
            speaker="user",
            provider="zipformer-30m",
            latency_ms=latency_ms,
        )

    def _transcribe_bytes(self, audio_bytes: bytes, mime_type: str) -> str:
        recognizer = self._get_recognizer()
        suffix = _suffix_for_mime_type(mime_type)

        with tempfile.TemporaryDirectory(prefix="v-voiceride-stt-") as temp_dir:
            input_path = Path(temp_dir) / f"input{suffix}"
            wav_path = Path(temp_dir) / "audio.wav"
            input_path.write_bytes(audio_bytes)
            self._decode_audio(input_path, wav_path)
            samples, sample_rate = _read_pcm_wav(wav_path)

        stream = recognizer.create_stream()
        stream.accept_waveform(sample_rate, samples)
        recognizer.decode_stream(stream)
        transcript = stream.result.text.strip()
        if not transcript:
            raise ZipformerSpeechToTextError("Zipformer returned an empty transcript.")
        return transcript

    def _get_recognizer(self) -> Any:
        if self._recognizer is not None:
            return self._recognizer

        required_files = {
            "encoder": self._model_dir / "encoder-epoch-20-avg-10.int8.onnx",
            "decoder": self._model_dir / "decoder-epoch-20-avg-10.int8.onnx",
            "joiner": self._model_dir / "joiner-epoch-20-avg-10.int8.onnx",
            "tokens": self._model_dir / "config.json",
        }
        missing_files = [str(path) for path in required_files.values() if not path.is_file()]
        if missing_files:
            raise ZipformerSpeechToTextError(
                "Zipformer model files are missing: " + ", ".join(missing_files)
            )

        try:
            import sherpa_onnx
        except ImportError as exc:
            raise ZipformerSpeechToTextError("sherpa-onnx is not installed.") from exc

        self._recognizer = sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=str(required_files["encoder"]),
            decoder=str(required_files["decoder"]),
            joiner=str(required_files["joiner"]),
            tokens=str(required_files["tokens"]),
            num_threads=2,
            sample_rate=16000,
            feature_dim=80,
            decoding_method="greedy_search",
            provider="cpu",
        )
        return self._recognizer

    def _decode_audio(self, input_path: Path, wav_path: Path) -> None:
        ffmpeg_path = self._resolve_ffmpeg_path()
        command = [
            ffmpeg_path,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(input_path),
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            str(wav_path),
        ]
        try:
            subprocess.run(
                command,
                check=True,
                capture_output=True,
                timeout=self._timeout_seconds,
            )
        except subprocess.TimeoutExpired as exc:
            raise ZipformerSpeechToTextError("Audio decoding timed out.") from exc
        except (subprocess.CalledProcessError, OSError) as exc:
            raise ZipformerSpeechToTextError("Audio could not be decoded.") from exc

    def _resolve_ffmpeg_path(self) -> str:
        if self._ffmpeg_path == "imageio":
            try:
                import imageio_ffmpeg
            except ImportError as exc:
                raise ZipformerSpeechToTextError("imageio-ffmpeg is not installed.") from exc
            return imageio_ffmpeg.get_ffmpeg_exe()

        if shutil.which(self._ffmpeg_path) or Path(self._ffmpeg_path).is_file():
            return self._ffmpeg_path

        raise ZipformerSpeechToTextError("FFmpeg is not installed or STT_FFMPEG_PATH is invalid.")


def _read_audio_bytes(speech_audio: SpeechAudio) -> bytes:
    if speech_audio.audio_base64:
        return base64.b64decode(speech_audio.audio_base64)

    if speech_audio.audio_path:
        return Path(speech_audio.audio_path).read_bytes()

    raise ValueError("SpeechAudio needs audio_base64 or audio_path.")


def _suffix_for_mime_type(mime_type: str) -> str:
    mime_type = mime_type.lower()
    if "webm" in mime_type:
        return ".webm"
    if "ogg" in mime_type:
        return ".ogg"
    if "mpeg" in mime_type or "mp3" in mime_type:
        return ".mp3"
    if "mp4" in mime_type:
        return ".mp4"
    if "wav" in mime_type:
        return ".wav"
    return ".webm"


def _read_pcm_wav(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wav_file:
        if wav_file.getnchannels() != 1 or wav_file.getsampwidth() != 2:
            raise ZipformerSpeechToTextError("Decoded audio is not mono 16-bit PCM.")
        sample_rate = wav_file.getframerate()
        pcm = array("h", wav_file.readframes(wav_file.getnframes()))

    return np.asarray(pcm, dtype=np.float32) / 32768.0, sample_rate

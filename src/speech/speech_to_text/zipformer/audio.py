from __future__ import annotations

import base64
import shutil
import subprocess
import wave
from array import array
from pathlib import Path

import numpy as np

from schemas import SpeechAudio

from .errors import ZipformerSpeechToTextError


def read_audio_bytes(speech_audio: SpeechAudio) -> bytes:
    if speech_audio.audio_base64:
        return base64.b64decode(speech_audio.audio_base64)

    if speech_audio.audio_path:
        return Path(speech_audio.audio_path).read_bytes()

    raise ValueError("SpeechAudio needs audio_base64 or audio_path.")


def suffix_for_mime_type(mime_type: str) -> str:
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


def resolve_ffmpeg_path(ffmpeg_path: str) -> str:
    if ffmpeg_path == "imageio":
        try:
            import imageio_ffmpeg
        except ImportError as exc:
            raise ZipformerSpeechToTextError("imageio-ffmpeg is not installed.") from exc
        return imageio_ffmpeg.get_ffmpeg_exe()

    if shutil.which(ffmpeg_path) or Path(ffmpeg_path).is_file():
        return ffmpeg_path

    raise ZipformerSpeechToTextError("FFmpeg is not installed or STT_FFMPEG_PATH is invalid.")


def decode_audio_to_wav(
    input_path: Path,
    wav_path: Path,
    ffmpeg_path: str,
    timeout_seconds: int,
) -> None:
    command = [
        resolve_ffmpeg_path(ffmpeg_path),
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
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired as exc:
        raise ZipformerSpeechToTextError("Audio decoding timed out.") from exc
    except (subprocess.CalledProcessError, OSError) as exc:
        raise ZipformerSpeechToTextError("Audio could not be decoded.") from exc


def read_pcm_wav(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wav_file:
        if wav_file.getnchannels() != 1 or wav_file.getsampwidth() != 2:
            raise ZipformerSpeechToTextError("Decoded audio is not mono 16-bit PCM.")
        sample_rate = wav_file.getframerate()
        pcm = array("h", wav_file.readframes(wav_file.getnframes()))

    return np.asarray(pcm, dtype=np.float32) / 32768.0, sample_rate

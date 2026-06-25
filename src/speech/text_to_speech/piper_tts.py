from __future__ import annotations

import base64
import io
import os
import wave
from functools import lru_cache
from pathlib import Path
from typing import Any

from schemas import SpeechAudio, SpeechText

from .base import TextToSpeechService


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PIPER_MODEL_PATH = "tmp/tts/vi_VN-vais1000-medium.onnx"
DEFAULT_PIPER_CONFIG_PATH = "tmp/tts/vi_VN-vais1000-medium.onnx.json"


class PiperTextToSpeechService(TextToSpeechService):
    def __init__(
        self,
        model_path: str | None = None,
        config_path: str | None = None,
        use_cuda: bool | None = None,
    ) -> None:
        self._model_path = _resolve_project_path(
            model_path or os.getenv("TTS_PIPER_MODEL_PATH", DEFAULT_PIPER_MODEL_PATH)
        )
        self._config_path = _resolve_project_path(
            config_path or os.getenv("TTS_PIPER_CONFIG_PATH", DEFAULT_PIPER_CONFIG_PATH)
        )
        self._use_cuda = use_cuda if use_cuda is not None else _env_flag("TTS_PIPER_USE_CUDA")

    def synthesize(self, speech_text: SpeechText) -> SpeechAudio:
        voice = _load_voice(self._model_path, self._config_path, self._use_cuda)
        syn_config = _create_synthesis_config()

        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav_file:
            voice.synthesize_wav(speech_text.text, wav_file, syn_config=syn_config)

        return SpeechAudio(
            session_id=speech_text.session_id,
            audio_base64=base64.b64encode(buffer.getvalue()).decode("utf-8"),
            mime_type="audio/wav",
            language=speech_text.language,
        )


@lru_cache(maxsize=4)
def _load_voice(model_path: Path, config_path: Path, use_cuda: bool) -> Any:
    if not model_path.exists():
        raise ValueError(f"TTS_PIPER_MODEL_PATH không tồn tại: {model_path}")
    if not config_path.exists():
        raise ValueError(f"TTS_PIPER_CONFIG_PATH không tồn tại: {config_path}")

    try:
        from piper import PiperVoice
    except ImportError as exc:
        raise RuntimeError("Thiếu package piper-tts. Hãy cài dependencies Piper trước.") from exc

    return PiperVoice.load(
        model_path=str(model_path),
        config_path=str(config_path),
        use_cuda=use_cuda,
    )


def _create_synthesis_config() -> Any:
    try:
        from piper import SynthesisConfig
    except ImportError as exc:
        raise RuntimeError("Thiếu package piper-tts. Hãy cài dependencies Piper trước.") from exc

    return SynthesisConfig(
        volume=float(os.getenv("TTS_PIPER_VOLUME", "1")),
        length_scale=float(os.getenv("TTS_PIPER_LENGTH_SCALE", "1.0")),
        noise_scale=float(os.getenv("TTS_PIPER_NOISE_SCALE", "0.665")),
        noise_w_scale=float(os.getenv("TTS_PIPER_NOISE_W_SCALE", "0.8")),
        normalize_audio=_env_flag("TTS_PIPER_NORMALIZE_AUDIO"),
    )


def _env_flag(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in {"1", "true", "yes", "on"}


def _resolve_project_path(path: str) -> Path:
    resolved_path = Path(path)
    if resolved_path.is_absolute():
        return resolved_path
    return PROJECT_ROOT / resolved_path

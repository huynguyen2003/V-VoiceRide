from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from .audio import decode_audio_to_wav, read_pcm_wav, suffix_for_mime_type
from .config import ZipformerConfig
from .errors import ZipformerSpeechToTextError


class ZipformerRecognizer:
    def __init__(self, config: ZipformerConfig) -> None:
        self._config = config
        self._recognizer: Any | None = None

    def transcribe(self, audio_bytes: bytes, mime_type: str) -> str:
        recognizer = self._get_recognizer()
        suffix = suffix_for_mime_type(mime_type)

        with tempfile.TemporaryDirectory(prefix="v-voiceride-stt-") as temp_dir:
            input_path = Path(temp_dir) / f"input{suffix}"
            wav_path = Path(temp_dir) / "audio.wav"
            input_path.write_bytes(audio_bytes)
            decode_audio_to_wav(
                input_path=input_path,
                wav_path=wav_path,
                ffmpeg_path=self._config.ffmpeg_path,
                timeout_seconds=self._config.timeout_seconds,
            )
            samples, sample_rate = read_pcm_wav(wav_path)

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

        required_files = self._required_model_files()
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

    def _required_model_files(self) -> dict[str, Path]:
        return {
            "encoder": self._config.model_dir / "encoder-epoch-20-avg-10.int8.onnx",
            "decoder": self._config.model_dir / "decoder-epoch-20-avg-10.int8.onnx",
            "joiner": self._config.model_dir / "joiner-epoch-20-avg-10.int8.onnx",
            "tokens": self._config.model_dir / "config.json",
        }

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ZipformerConfig:
    model_dir: Path
    ffmpeg_path: str
    timeout_seconds: int
    max_audio_bytes: int
    provider: str


def load_zipformer_config(
    model_dir: str | None = None,
    ffmpeg_path: str | None = None,
    timeout_seconds: int | None = None,
    max_audio_bytes: int | None = None,
    provider: str | None = None,
) -> ZipformerConfig:
    return ZipformerConfig(
        model_dir=Path(
            model_dir or os.getenv("STT_ZIPFORMER_MODEL_DIR", "tmp/stt/zipformer-30m")
        ),
        ffmpeg_path=ffmpeg_path or os.getenv("STT_FFMPEG_PATH", "imageio"),
        timeout_seconds=timeout_seconds or int(os.getenv("STT_TIMEOUT_SECONDS", "30")),
        max_audio_bytes=max_audio_bytes
        or int(os.getenv("STT_MAX_AUDIO_BYTES", str(10 * 1024 * 1024))),
        provider=provider or os.getenv("STT_ZIPFORMER_PROVIDER", "cpu"),
    )

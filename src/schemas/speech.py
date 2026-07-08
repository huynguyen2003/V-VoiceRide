from dataclasses import dataclass


@dataclass
class SpeechText:
    """Đoạn text dùng trong luồng speech: output của STT hoặc input của TTS."""

    session_id: str
    text: str
    language: str = "vi"
    speaker: str | None = None
    is_final: bool = True
    provider: str | None = None
    latency_ms: int | None = None


@dataclass
class SpeechAudio:
    """Đoạn audio dùng trong luồng speech: input của STT hoặc output của TTS."""

    session_id: str
    audio_base64: str | None = None
    audio_path: str | None = None
    mime_type: str = "audio/webm"
    language: str = "vi"
    provider: str | None = None
    latency_ms: int | None = None
    audio_size_bytes: int | None = None
    audio_duration_sec: float | None = None
    real_time_factor: float | None = None

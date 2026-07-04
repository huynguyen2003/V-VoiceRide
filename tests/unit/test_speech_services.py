from pathlib import Path
import sys
import types

import pytest

from schemas import SpeechAudio, SpeechText
from speech import MockSpeechToTextService, MockTextToSpeechService
from speech import (
    create_speech_to_text_service,
    create_text_to_speech_service,
    is_speech_to_text_enabled,
    is_text_to_speech_enabled,
)
from speech.speech_to_text import ZipformerSpeechToTextError, ZipformerSpeechToTextService
from speech.speech_to_text.zipformer import ZipformerRecognizer, load_zipformer_config
from speech.text_to_speech import FPTAITextToSpeechService, PiperTextToSpeechService
from speech.text_to_speech.piper_tts import _load_voice


def test_mock_speech_to_text_returns_speech_text() -> None:
    service = MockSpeechToTextService(transcript="Đặt xe từ VinUni đến Bạch Mai.")

    result = service.transcribe(
        SpeechAudio(
            session_id="session-1",
            audio_base64="ZHVtbXk=",
            mime_type="audio/webm",
        )
    )

    assert result == SpeechText(
        session_id="session-1",
        text="Đặt xe từ VinUni đến Bạch Mai.",
        language="vi",
        speaker="user",
        provider="mock",
        latency_ms=0,
    )


def test_mock_text_to_speech_returns_speech_audio() -> None:
    service = MockTextToSpeechService(audio_base64="YXVkaW8=")

    result = service.synthesize(
        SpeechText(
            session_id="session-1",
            text="Bạn muốn đặt xe đến Bạch Mai đúng không?",
            speaker="assistant",
        )
    )

    assert result == SpeechAudio(
        session_id="session-1",
        audio_base64="YXVkaW8=",
        mime_type="audio/mpeg",
        language="vi",
        provider=None,
        latency_ms=None,
        audio_size_bytes=None,
    )


def test_speech_factories_choose_stt_and_tts_independently(monkeypatch) -> None:
    monkeypatch.setenv("STT_PROVIDER", "zipformer")
    monkeypatch.setenv("TTS_PROVIDER", "fpt_ai")

    assert isinstance(create_speech_to_text_service(), ZipformerSpeechToTextService)
    assert isinstance(create_text_to_speech_service(), FPTAITextToSpeechService)


def test_speech_factory_can_choose_piper_tts(monkeypatch) -> None:
    monkeypatch.setenv("TTS_PROVIDER", "piper")

    assert isinstance(create_text_to_speech_service(), PiperTextToSpeechService)


def test_piper_tts_defaults_to_current_local_model(monkeypatch) -> None:
    monkeypatch.delenv("TTS_PIPER_MODEL_PATH", raising=False)
    monkeypatch.delenv("TTS_PIPER_CONFIG_PATH", raising=False)
    project_root = Path(__file__).resolve().parents[2]

    service = PiperTextToSpeechService()

    assert service._model_path == project_root / "tmp/tts/vi_VN-vais1000-medium.onnx"
    assert service._config_path == project_root / "tmp/tts/vi_VN-vais1000-medium.onnx.json"


def test_piper_tts_returns_metadata_with_fake_runtime(monkeypatch, tmp_path) -> None:
    model_path = tmp_path / "voice.onnx"
    config_path = tmp_path / "voice.onnx.json"
    model_path.write_bytes(b"fake-model")
    config_path.write_text("{}", encoding="utf-8")

    class FakePiperVoice:
        @classmethod
        def load(cls, model_path: str, config_path: str, use_cuda: bool) -> "FakePiperVoice":
            assert Path(model_path).exists()
            assert Path(config_path).exists()
            assert use_cuda is False
            return cls()

        def synthesize_wav(self, text: str, wav_file, syn_config=None) -> None:
            assert "Xin chào" in text
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(16000)
            wav_file.writeframes(b"\x00\x00" * 160)

    class FakeSynthesisConfig:
        def __init__(self, **kwargs) -> None:
            self.kwargs = kwargs

    fake_piper = types.ModuleType("piper")
    fake_piper.PiperVoice = FakePiperVoice
    fake_piper.SynthesisConfig = FakeSynthesisConfig
    monkeypatch.setitem(sys.modules, "piper", fake_piper)
    _load_voice.cache_clear()

    try:
        service = PiperTextToSpeechService(
            model_path=str(model_path),
            config_path=str(config_path),
            use_cuda=False,
        )
        result = service.synthesize(
            SpeechText(session_id="session-1", text="Xin chào", speaker="assistant")
        )
    finally:
        _load_voice.cache_clear()

    assert result.provider == "piper"
    assert result.mime_type == "audio/wav"
    assert result.latency_ms is not None
    assert result.latency_ms >= 0
    assert result.audio_size_bytes is not None
    assert result.audio_size_bytes > 0
    assert result.audio_duration_sec == 0.01
    assert result.real_time_factor is not None
    assert result.real_time_factor >= 0


def test_speech_factory_defaults_to_zipformer(monkeypatch) -> None:
    monkeypatch.delenv("STT_PROVIDER", raising=False)

    assert isinstance(create_speech_to_text_service(), ZipformerSpeechToTextService)


def test_speech_factories_reject_unknown_providers(monkeypatch) -> None:
    monkeypatch.setenv("STT_PROVIDER", "unknown")
    monkeypatch.setenv("TTS_PROVIDER", "unknown")

    with pytest.raises(ValueError, match="STT_PROVIDER"):
        create_speech_to_text_service()

    with pytest.raises(ValueError, match="TTS_PROVIDER"):
        create_text_to_speech_service()


def test_speech_feature_flags_default_to_enabled(monkeypatch) -> None:
    monkeypatch.delenv("STT_ENABLED", raising=False)
    monkeypatch.delenv("TTS_ENABLED", raising=False)

    assert is_speech_to_text_enabled() is True
    assert is_text_to_speech_enabled() is True


def test_speech_feature_flags_can_be_disabled(monkeypatch) -> None:
    monkeypatch.setenv("STT_ENABLED", "false")
    monkeypatch.setenv("TTS_ENABLED", "0")

    assert is_speech_to_text_enabled() is False
    assert is_text_to_speech_enabled() is False


def test_zipformer_reports_missing_model_files(tmp_path) -> None:
    service = ZipformerSpeechToTextService(model_dir=str(tmp_path))

    with pytest.raises(ZipformerSpeechToTextError, match="model files are missing"):
        service.transcribe(
            SpeechAudio(
                session_id="session-1",
                audio_base64="ZHVtbXk=",
                mime_type="audio/webm",
            )
        )


def test_zipformer_uses_current_local_model_file_names(tmp_path) -> None:
    recognizer = ZipformerRecognizer(load_zipformer_config(model_dir=str(tmp_path)))

    assert recognizer._required_model_files() == {
        "encoder": tmp_path / "encoder.int8.onnx",
        "decoder": tmp_path / "decoder.onnx",
        "joiner": tmp_path / "joiner.int8.onnx",
        "tokens": tmp_path / "tokens.txt",
    }


def test_zipformer_provider_defaults_to_cpu(monkeypatch, tmp_path) -> None:
    monkeypatch.delenv("STT_ZIPFORMER_PROVIDER", raising=False)

    config = load_zipformer_config(model_dir=str(tmp_path))

    assert config.provider == "cpu"


def test_zipformer_provider_can_use_cuda(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("STT_ZIPFORMER_PROVIDER", "cuda")

    config = load_zipformer_config(model_dir=str(tmp_path))

    assert config.provider == "cuda"


def test_zipformer_passes_provider_to_sherpa(monkeypatch, tmp_path) -> None:
    for filename in ["encoder.int8.onnx", "decoder.onnx", "joiner.int8.onnx", "tokens.txt"]:
        (tmp_path / filename).write_text("fake", encoding="utf-8")

    captured_kwargs = {}

    class FakeOfflineRecognizer:
        @staticmethod
        def from_transducer(**kwargs):
            captured_kwargs.update(kwargs)
            return object()

    fake_sherpa = types.ModuleType("sherpa_onnx")
    fake_sherpa.OfflineRecognizer = FakeOfflineRecognizer
    monkeypatch.setitem(sys.modules, "sherpa_onnx", fake_sherpa)

    recognizer = ZipformerRecognizer(
        load_zipformer_config(model_dir=str(tmp_path), provider="cuda")
    )

    assert recognizer._get_recognizer() is not None
    assert captured_kwargs["provider"] == "cuda"


def test_zipformer_normalizes_transcript_to_lowercase(tmp_path) -> None:
    class FakeRecognizer:
        def transcribe(self, audio_bytes: bytes, mime_type: str) -> str:
            assert audio_bytes == b"dummy"
            assert mime_type == "audio/webm"
            return "DUA TOI DEN VINUNI"

    service = ZipformerSpeechToTextService(model_dir=str(tmp_path))
    service._recognizer = FakeRecognizer()

    result = service.transcribe(
        SpeechAudio(
            session_id="session-1",
            audio_base64="ZHVtbXk=",
            mime_type="audio/webm",
        )
    )

    assert result.text == "dua toi den vinuni"

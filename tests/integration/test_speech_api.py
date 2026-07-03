from fastapi.testclient import TestClient
import pytest

from app import app
from speech.text_to_speech.piper_tts import (
    DEFAULT_PIPER_CONFIG_PATH,
    DEFAULT_PIPER_MODEL_PATH,
    _load_voice,
    _resolve_project_path,
)


def test_transcribe_endpoint_with_mock_provider(monkeypatch, user_client) -> None:
    monkeypatch.setenv("STT_ENABLED", "true")
    monkeypatch.setenv("STT_PROVIDER", "mock")

    response = user_client.post(
        "/speech/transcribe",
        json={
            "session_id": "session-1",
            "audio_base64": "ZHVtbXk=",
            "mime_type": "audio/webm",
            "language": "vi",
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "session_id": "session-1",
        "text": "Đây là transcript mẫu.",
        "language": "vi",
        "speaker": "user",
        "is_final": True,
        "provider": "mock",
        "latency_ms": 0,
    }


def test_synthesize_endpoint_with_mock_provider(monkeypatch, user_client) -> None:
    monkeypatch.setenv("TTS_ENABLED", "true")
    monkeypatch.setenv("TTS_PROVIDER", "mock")

    response = user_client.post(
        "/speech/synthesize",
        json={
            "session_id": "session-1",
            "text": "Bạn muốn đặt xe đúng không?",
            "language": "vi",
            "speaker": "assistant",
            "is_final": True,
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "session_id": "session-1",
        "audio_base64": "mock-audio-base64",
        "audio_path": None,
        "mime_type": "audio/mpeg",
        "language": "vi",
        "provider": None,
        "latency_ms": None,
        "audio_size_bytes": None,
        "audio_duration_sec": None,
        "real_time_factor": None,
    }


def test_synthesize_endpoint_with_piper_provider_when_available(monkeypatch, user_client) -> None:
    pytest.importorskip("piper")
    model_path = _resolve_project_path(DEFAULT_PIPER_MODEL_PATH)
    config_path = _resolve_project_path(DEFAULT_PIPER_CONFIG_PATH)
    if not model_path.exists() or not config_path.exists():
        pytest.skip("Piper model/config files are not available in this environment.")

    monkeypatch.setenv("TTS_ENABLED", "true")
    monkeypatch.setenv("TTS_PROVIDER", "piper")
    _load_voice.cache_clear()

    try:
        response = user_client.post(
            "/speech/synthesize",
            json={
                "session_id": "session-1",
                "text": "Xin chào, tôi là trợ lý đặt xe V-VoiceRide.",
                "language": "vi",
                "speaker": "assistant",
                "is_final": True,
            },
        )
    finally:
        _load_voice.cache_clear()

    assert response.status_code == 200
    data = response.json()
    assert data["provider"] == "piper"
    assert data["latency_ms"] >= 0
    assert data["audio_size_bytes"] > 0
    assert data["audio_duration_sec"] is None or data["audio_duration_sec"] > 0
    assert data["real_time_factor"] is None or data["real_time_factor"] >= 0
    assert data["mime_type"] == "audio/wav"


def test_web_assets_are_served() -> None:
    client = TestClient(app)

    index_response = client.get("/")
    js_response = client.get("/static/app.js")
    css_response = client.get("/static/styles.css")

    assert index_response.status_code == 200
    assert js_response.status_code == 200
    assert css_response.status_code == 200


def test_transcribe_endpoint_returns_503_when_disabled(monkeypatch, user_client) -> None:
    monkeypatch.setenv("STT_ENABLED", "false")

    response = user_client.post(
        "/speech/transcribe",
        json={
            "session_id": "session-1",
            "audio_base64": "ZHVtbXk=",
            "mime_type": "audio/webm",
            "language": "vi",
        },
    )

    assert response.status_code == 503
    assert "STT_ENABLED=false" in response.json()["detail"]


def test_synthesize_endpoint_returns_503_when_disabled(monkeypatch, user_client) -> None:
    monkeypatch.setenv("TTS_ENABLED", "false")

    response = user_client.post(
        "/speech/synthesize",
        json={
            "session_id": "session-1",
            "text": "Xin chào",
            "language": "vi",
            "speaker": "assistant",
        },
    )

    assert response.status_code == 503
    assert "TTS_ENABLED=false" in response.json()["detail"]

from fastapi.testclient import TestClient

from app import app


def test_transcribe_endpoint_with_mock_provider(monkeypatch) -> None:
    monkeypatch.setenv("STT_ENABLED", "true")
    monkeypatch.setenv("STT_PROVIDER", "mock")
    client = TestClient(app)

    response = client.post(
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


def test_synthesize_endpoint_with_mock_provider(monkeypatch) -> None:
    monkeypatch.setenv("TTS_ENABLED", "true")
    monkeypatch.setenv("TTS_PROVIDER", "mock")
    client = TestClient(app)

    response = client.post(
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
    }


def test_web_assets_are_served() -> None:
    client = TestClient(app)

    index_response = client.get("/")
    js_response = client.get("/static/app.js")
    css_response = client.get("/static/styles.css")

    assert index_response.status_code == 200
    assert js_response.status_code == 200
    assert css_response.status_code == 200


def test_transcribe_endpoint_returns_503_when_disabled(monkeypatch) -> None:
    monkeypatch.setenv("STT_ENABLED", "false")

    response = TestClient(app).post(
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


def test_synthesize_endpoint_returns_503_when_disabled(monkeypatch) -> None:
    monkeypatch.setenv("TTS_ENABLED", "false")

    response = TestClient(app).post(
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

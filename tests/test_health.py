from v_voiceride import get_health_status


def test_get_health_status_returns_ok_payload() -> None:
    assert get_health_status() == {
        "app": "v-voiceride",
        "status": "ok",
    }

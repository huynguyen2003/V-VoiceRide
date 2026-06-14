"""Small health helper used to verify the project setup."""


def get_health_status() -> dict[str, str]:
    """Return a minimal status payload for smoke tests."""
    return {
        "app": "v-voiceride",
        "status": "ok",
    }

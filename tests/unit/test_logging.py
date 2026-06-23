import logging

from core import configure_logging


def test_configure_logging_uses_env_level(monkeypatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")

    configure_logging()

    assert logging.getLogger().getEffectiveLevel() == logging.DEBUG

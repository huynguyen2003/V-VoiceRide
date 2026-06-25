import json
import logging

from core import JsonEventFormatter, configure_logging, log_event


def test_configure_logging_uses_env_level(monkeypatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")

    configure_logging()

    assert logging.getLogger().getEffectiveLevel() == logging.DEBUG


def test_log_event_redacts_sensitive_fields_by_default(monkeypatch, caplog) -> None:
    monkeypatch.delenv("EVAL_LOGGING", raising=False)
    caplog.set_level(logging.INFO)
    logger = logging.getLogger("test.redaction")

    log_event(
        logger,
        "conversation_turn_received",
        "Conversation turn received",
        session_id="session-1",
        user_message="Don toi o VinUni",
    )

    record = caplog.records[0]
    assert record.event == "conversation_turn_received"
    assert record.event_fields["session_id"] == "session-1"
    assert record.event_fields["user_message"] == "[redacted]"


def test_log_event_keeps_sensitive_fields_for_eval(monkeypatch, caplog) -> None:
    monkeypatch.setenv("EVAL_LOGGING", "true")
    caplog.set_level(logging.INFO)
    logger = logging.getLogger("test.eval")

    log_event(
        logger,
        "stt_completed",
        "Speech transcription completed",
        session_id="session-1",
        transcript="Dua toi den Bach Mai",
    )

    assert caplog.records[0].event_fields["transcript"] == "Dua toi den Bach Mai"


def test_json_event_formatter_outputs_parseable_json(monkeypatch) -> None:
    monkeypatch.setenv("EVAL_LOGGING", "true")
    record = logging.LogRecord(
        name="test.formatter",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Dialogue action decision",
        args=(),
        exc_info=None,
    )
    record.event = "dialogue_action_decision"
    record.event_fields = {
        "session_id": "session-1",
        "allowed": True,
        "state_after": "awaiting_confirmation",
    }

    payload = json.loads(JsonEventFormatter().format(record))

    assert payload["event"] == "dialogue_action_decision"
    assert payload["session_id"] == "session-1"
    assert payload["allowed"] is True

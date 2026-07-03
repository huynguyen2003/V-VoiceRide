import json
import logging
import os
from datetime import datetime, timezone
from typing import Any


_SENSITIVE_FIELDS = {
    "assistant_message",
    "map_query",
    "transcript",
    "tts_text",
    "user_message",
}


class JsonEventFormatter(logging.Formatter):
    """Format app logs as JSON lines so eval runs can parse them."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        event = getattr(record, "event", None)
        if event:
            payload["event"] = event
            payload.update(getattr(record, "event_fields", {}))

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging() -> None:
    """Configure app logging."""

    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, log_level, logging.INFO),
        format="%(message)s",
        force=True,
    )
    for handler in logging.getLogger().handlers:
        handler.setFormatter(JsonEventFormatter())


def is_eval_logging_enabled() -> bool:
    return os.getenv("EVAL_LOGGING", "false").lower() in {"1", "true", "yes", "on"}


def log_event(
    logger: logging.Logger,
    event: str,
    message: str,
    *,
    level: int = logging.INFO,
    exc_info: bool = False,
    **fields: Any,
) -> None:
    logger.log(
        level,
        message,
        extra={
            "event": event,
            "event_fields": _sanitize_fields(fields),
        },
        exc_info=exc_info,
    )


def _sanitize_fields(fields: dict[str, Any]) -> dict[str, Any]:
    if is_eval_logging_enabled():
        return fields

    return {
        key: "[redacted]" if key in _SENSITIVE_FIELDS and value is not None else value
        for key, value in fields.items()
    }

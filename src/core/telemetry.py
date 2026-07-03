from __future__ import annotations

import os
import threading
from datetime import datetime, timezone
from typing import Any


_EVENTS: list[dict[str, Any]] = []
_LOCK = threading.Lock()


def is_telemetry_collection_enabled() -> bool:
    return os.getenv("EVAL_COLLECT_TELEMETRY", "false").lower() in {"1", "true", "yes", "on"}


def record_metric(event: str, **fields: Any) -> None:
    """Record in-process benchmark telemetry when eval collection is enabled."""

    if not is_telemetry_collection_enabled():
        return

    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        **fields,
    }
    with _LOCK:
        _EVENTS.append(payload)


def reset_metrics() -> None:
    if not is_telemetry_collection_enabled():
        return
    with _LOCK:
        _EVENTS.clear()


def drain_metrics() -> list[dict[str, Any]]:
    if not is_telemetry_collection_enabled():
        return []
    with _LOCK:
        events = list(_EVENTS)
        _EVENTS.clear()
    return events

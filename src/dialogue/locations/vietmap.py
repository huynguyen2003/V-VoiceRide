import json
import logging
import os
from dataclasses import dataclass
from time import perf_counter
from typing import Any
from urllib.parse import urlencode
from urllib.request import urlopen

from core import log_event, record_metric
from schemas import LocationCandidate


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class VietmapLocationResolver:
    api_key: str | None = None
    search_url: str | None = None
    display_type: str | None = None
    focus: str | None = None
    city_id: str | None = None
    admin_new: str | None = None
    timeout_seconds: float | None = None

    def search(self, text: str) -> list[LocationCandidate]:
        query = text.strip()
        if not query:
            return []

        api_key = self.api_key or os.getenv("VIETMAP_API_KEY")
        if not api_key:
            _record_map_failed(query, "MissingAPIKey", 0)
            raise ValueError("VIETMAP_API_KEY chua duoc cau hinh.")

        params = {
            "apikey": api_key,
            "text": query,
            "display_type": self.display_type or os.getenv("VIETMAP_DISPLAY_TYPE", "5"),
        }
        focus = self.focus or os.getenv("VIETMAP_FOCUS")
        if focus:
            params["focus"] = focus
        city_id = self.city_id or os.getenv("VIETMAP_CITY_ID")
        if city_id:
            params["cityId"] = city_id
        admin_new = self.admin_new or os.getenv("VIETMAP_ADMIN_NEW")
        if admin_new:
            params["admin_new"] = admin_new

        base_url = self.search_url or os.getenv(
            "VIETMAP_SEARCH_URL",
            "https://maps.vietmap.vn/api/search/v4",
        )
        timeout = self.timeout_seconds or float(os.getenv("VIETMAP_TIMEOUT_SECONDS", "5"))
        started_at = perf_counter()
        try:
            with urlopen(f"{base_url}?{urlencode(params)}", timeout=timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            latency_ms = _elapsed_ms(started_at)
            _record_map_failed(query, exc.__class__.__name__, latency_ms)
            raise

        if not isinstance(data, list):
            _record_map_completed(query, _elapsed_ms(started_at), 0)
            return []
        candidates = [_candidate_from_item(item) for item in data if isinstance(item, dict)]
        _record_map_completed(query, _elapsed_ms(started_at), len(candidates))
        return candidates


def _candidate_from_item(item: dict[str, Any]) -> LocationCandidate:
    return LocationCandidate(
        ref_id=str(item.get("ref_id") or ""),
        name=str(item.get("name") or ""),
        display=str(item.get("display") or item.get("name") or ""),
        address=_optional_string(item.get("address")),
    )


def _optional_string(value: Any) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _record_map_completed(query: str, latency_ms: int, candidate_count: int) -> None:
    fields = {
        "module": "map",
        "map_provider": "vietmap",
        "map_query": query,
        "map_latency_ms": latency_ms,
        "candidate_count": candidate_count,
        "ambiguous_result": candidate_count > 1,
        "no_candidate": candidate_count == 0,
        "map_error_type": None,
    }
    record_metric("map_search_completed", **fields)
    log_event(
        logger,
        "map_search_completed",
        "Vietmap search completed",
        **fields,
    )


def _record_map_failed(query: str, error_type: str, latency_ms: int) -> None:
    fields = {
        "module": "map",
        "map_provider": "vietmap",
        "map_query": query,
        "map_latency_ms": latency_ms,
        "candidate_count": None,
        "ambiguous_result": False,
        "no_candidate": False,
        "map_error_type": error_type,
    }
    record_metric("map_search_failed", **fields)
    log_event(
        logger,
        "map_search_failed",
        "Vietmap search failed",
        level=logging.ERROR,
        **fields,
    )


def _elapsed_ms(started_at: float) -> int:
    return round((perf_counter() - started_at) * 1000)

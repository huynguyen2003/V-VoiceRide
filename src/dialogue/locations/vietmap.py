import json
import os
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode
from urllib.request import urlopen

from schemas import LocationCandidate


@dataclass(frozen=True)
class VietmapLocationResolver:
    api_key: str | None = None
    search_url: str | None = None
    display_type: str | None = None
    focus: str | None = None
    timeout_seconds: float | None = None

    def search(self, text: str) -> list[LocationCandidate]:
        query = text.strip()
        if not query:
            return []

        api_key = self.api_key or os.getenv("VIETMAP_API_KEY")
        if not api_key:
            raise ValueError("VIETMAP_API_KEY chua duoc cau hinh.")

        params = {
            "apikey": api_key,
            "text": query,
            "display_type": self.display_type or os.getenv("VIETMAP_DISPLAY_TYPE", "5"),
        }
        focus = self.focus or os.getenv("VIETMAP_FOCUS")
        if focus:
            params["focus"] = focus

        base_url = self.search_url or os.getenv(
            "VIETMAP_SEARCH_URL",
            "https://maps.vietmap.vn/api/search/v4",
        )
        timeout = self.timeout_seconds or float(os.getenv("VIETMAP_TIMEOUT_SECONDS", "5"))
        with urlopen(f"{base_url}?{urlencode(params)}", timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))

        if not isinstance(data, list):
            return []
        return [_candidate_from_item(item) for item in data if isinstance(item, dict)]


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

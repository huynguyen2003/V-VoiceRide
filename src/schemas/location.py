from dataclasses import dataclass


@dataclass
class LocationCandidate:
    """Location candidate returned by the map provider for user selection."""

    ref_id: str
    name: str
    display: str
    address: str | None = None


@dataclass
class BookingLocation:
    """Resolved location selected for a booking."""

    ref_id: str
    name: str
    display: str
    address: str | None = None


@dataclass
class PendingLocationResolution:
    """Candidate list waiting for the user to choose by number."""

    field_name: str
    original_text: str
    candidates: list[LocationCandidate]


@dataclass
class DeferredLocationResolution:
    """Extracted location text to resolve after the current pending choice."""

    field_name: str
    original_text: str

from typing import Protocol

from schemas import BookingLocation, LocationCandidate


class LocationResolver(Protocol):
    def search(self, text: str) -> list[LocationCandidate]:
        """Return location candidates for user-provided text."""


def booking_location_from_candidate(candidate: LocationCandidate) -> BookingLocation:
    return BookingLocation(
        ref_id=candidate.ref_id,
        name=candidate.name,
        display=candidate.display,
        address=candidate.address,
    )

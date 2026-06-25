from dataclasses import dataclass

from .location import BookingLocation


@dataclass
class MockBooking:
    """Mock booking created only after explicit user confirmation."""

    booking_id: str
    pickup: BookingLocation | str
    destination: BookingLocation | str
    vehicle_type: str
    status: str = "mock_confirmed"

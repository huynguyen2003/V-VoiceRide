import os

from .base import LocationResolver
from .vietmap import VietmapLocationResolver


def create_location_resolver() -> LocationResolver:
    provider = os.getenv("MAP_PROVIDER", "vietmap").lower()
    if provider == "vietmap":
        return VietmapLocationResolver()

    raise ValueError(f"MAP_PROVIDER khong duoc ho tro: {provider}")

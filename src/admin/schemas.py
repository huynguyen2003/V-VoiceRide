from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict


class AdminUserResponse(BaseModel):
    id: int
    email: str
    display_name: str
    role: str
    email_verified_at: datetime | None
    disabled_at: datetime | None
    created_at: datetime


class UserDisabledUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    disabled: bool


class BookingStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["cancelled", "completed"]


class AdminBookingResponse(BaseModel):
    booking_id: str
    owner_user_id: int
    owner_email: str
    owner_display_name: str
    pickup_text: str
    pickup_json: dict[str, Any] | None
    destination_text: str
    destination_json: dict[str, Any] | None
    vehicle_type: str
    status: str
    created_at: datetime
    updated_at: datetime


class AuditLogResponse(BaseModel):
    id: int
    actor_user_id: int | None
    action: str
    entity_type: str
    entity_id: str
    before_json: dict[str, Any] | None
    after_json: dict[str, Any] | None
    created_at: datetime


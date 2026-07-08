from typing import Annotated, Literal, TypeAlias

from pydantic import BaseModel, ConfigDict, Field, model_validator

BookingField = Literal["pickup", "destination", "vehicle_type"]
LocationKind = Literal["specific", "personal_reference"]
ReadbackScope = Literal["last_response", "booking", "both"]


class DialogueActionModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


class LocationInput(DialogueActionModel):
    text: str = Field(min_length=1)
    kind: LocationKind


class UpdateBookingSlotsAction(DialogueActionModel):
    action: Literal["update_booking_slots"] = "update_booking_slots"
    pickup: LocationInput | None = None
    destination: LocationInput | None = None
    vehicle_type: str | None = None

    @model_validator(mode="after")
    def require_multiple_slots(self) -> "UpdateBookingSlotsAction":
        provided_count = sum(
            value is not None
            for value in (self.pickup, self.destination, self.vehicle_type)
        )
        if provided_count < 2:
            raise ValueError("At least two booking slots must be provided.")
        return self


class UpdatePickupAction(DialogueActionModel):
    action: Literal["update_pickup"] = "update_pickup"
    pickup: LocationInput


class UpdateDestinationAction(DialogueActionModel):
    action: Literal["update_destination"] = "update_destination"
    destination: LocationInput


class UpdateVehicleTypeAction(DialogueActionModel):
    action: Literal["update_vehicle_type"] = "update_vehicle_type"
    vehicle_type: str = Field(min_length=1)


class SelectLocationAction(DialogueActionModel):
    action: Literal["select_location"] = "select_location"
    candidate_number: int = Field(ge=1)


class RefineLocationAction(DialogueActionModel):
    action: Literal["refine_location"] = "refine_location"
    query: str = Field(min_length=1)


class ChangeBookingFieldAction(DialogueActionModel):
    action: Literal["change_booking_field"] = "change_booking_field"
    field_name: BookingField


class ConfirmBookingAction(DialogueActionModel):
    action: Literal["confirm_booking"] = "confirm_booking"


class RejectConfirmationAction(DialogueActionModel):
    action: Literal["reject_confirmation"] = "reject_confirmation"


class ReadbackAction(DialogueActionModel):
    action: Literal["readback"] = "readback"
    scope: ReadbackScope


class UnsupportedAction(DialogueActionModel):
    action: Literal["unsupported"] = "unsupported"
    reason: str = "unclear_request"


class StartBookingAction(DialogueActionModel):
    action: Literal["start_booking"] = "start_booking"


DialogueAction: TypeAlias = Annotated[
    (
        UpdateBookingSlotsAction
        | UpdatePickupAction
        | UpdateDestinationAction
        | UpdateVehicleTypeAction
        | SelectLocationAction
        | RefineLocationAction
        | ChangeBookingFieldAction
        | ConfirmBookingAction
        | RejectConfirmationAction
        | ReadbackAction
        | StartBookingAction
        | UnsupportedAction
    ),
    Field(discriminator="action"),
]


class DialogueActionEnvelope(DialogueActionModel):
    result: DialogueAction

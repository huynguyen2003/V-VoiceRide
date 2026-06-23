from schemas import ConversationContext

from dialogue.actions.models import (
    LocationInput,
    UpdateBookingSlotsAction,
    UpdateDestinationAction,
    UpdatePickupAction,
    UpdateVehicleTypeAction,
)

from .context import (
    ExtractedBookingSlots,
    detect_booking_slot_changes,
    discard_exact_location_duplicates,
    mark_draft_changed,
    next_collection_state,
    slot_snapshot,
    update_booking_context,
)
from .location import LocationWorkflow
from .result import DialogueExecutionResult


class SlotUpdateWorkflow:
    def __init__(self, location_workflow: LocationWorkflow) -> None:
        self._location_workflow = location_workflow

    def update_many(
        self,
        action: UpdateBookingSlotsAction,
        context: ConversationContext,
    ) -> DialogueExecutionResult:
        return self._update(
            ExtractedBookingSlots(
                pickup=_specific_text(action.pickup),
                destination=_specific_text(action.destination),
                vehicle_type=action.vehicle_type,
            ),
            context,
            unresolved_field=_unresolved_field(action.pickup, action.destination),
        )

    def update_pickup(
        self,
        action: UpdatePickupAction,
        context: ConversationContext,
    ) -> DialogueExecutionResult:
        return self._update(
            ExtractedBookingSlots(pickup=_specific_text(action.pickup)),
            context,
            unresolved_field=(
                "pickup" if action.pickup.kind == "personal_reference" else None
            ),
        )

    def update_destination(
        self,
        action: UpdateDestinationAction,
        context: ConversationContext,
    ) -> DialogueExecutionResult:
        return self._update(
            ExtractedBookingSlots(destination=_specific_text(action.destination)),
            context,
            unresolved_field=(
                "destination"
                if action.destination.kind == "personal_reference"
                else None
            ),
        )

    def update_vehicle_type(
        self,
        action: UpdateVehicleTypeAction,
        context: ConversationContext,
    ) -> DialogueExecutionResult:
        return self._update(
            ExtractedBookingSlots(vehicle_type=action.vehicle_type),
            context,
        )

    def _update(
        self,
        extracted: ExtractedBookingSlots,
        context: ConversationContext,
        unresolved_field: str | None = None,
    ) -> DialogueExecutionResult:
        discard_exact_location_duplicates(context, extracted)
        changes = detect_booking_slot_changes(context, extracted)
        had_booking = context.booking is not None

        location_result = self._location_workflow.resolve_updates(context, extracted)
        if location_result:
            mark_draft_changed(context)
            location_result.slot_changes = [
                (change.field_name, change.new_value) for change in changes
            ]
            return location_result

        before = slot_snapshot(context)
        update_booking_context(context, extracted)
        if before != slot_snapshot(context):
            mark_draft_changed(context)
        elif had_booking and changes:
            mark_draft_changed(context)

        context.state = next_collection_state(context)
        if unresolved_field and not any(
            (extracted.pickup, extracted.destination, extracted.vehicle_type)
        ):
            label = "điểm đón" if unresolved_field == "pickup" else "điểm đến"
            return DialogueExecutionResult(
                context=context,
                outcome="clarify_location",
                message=f"Bạn vui lòng cung cấp địa chỉ cụ thể cho {label}.",
            )
        return DialogueExecutionResult(
            context=context,
            slot_changes=[(change.field_name, change.new_value) for change in changes],
        )


def _specific_text(location: LocationInput | None) -> str | None:
    if location is None or location.kind != "specific":
        return None
    return location.text


def _unresolved_field(
    pickup: LocationInput | None,
    destination: LocationInput | None,
) -> str | None:
    if pickup is not None and pickup.kind == "personal_reference":
        return "pickup"
    if destination is not None and destination.kind == "personal_reference":
        return "destination"
    return None

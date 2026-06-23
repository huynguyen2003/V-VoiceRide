from schemas import ConversationContext

from dialogue.locations import LocationResolver
from dialogue.workflows.confirmation import ConfirmationWorkflow
from dialogue.workflows.location import LocationWorkflow
from dialogue.workflows.result import DialogueExecutionResult
from dialogue.workflows.slots import SlotUpdateWorkflow

from .models import (
    ChangeBookingFieldAction,
    ConfirmBookingAction,
    DialogueAction,
    RefineLocationAction,
    RejectConfirmationAction,
    SelectLocationAction,
    UnsupportedAction,
    UpdateBookingSlotsAction,
    UpdateDestinationAction,
    UpdatePickupAction,
    UpdateVehicleTypeAction,
)


class DialogueActionExecutor:
    def __init__(
        self,
        location_resolver: LocationResolver | None = None,
        *,
        slot_workflow: SlotUpdateWorkflow | None = None,
        location_workflow: LocationWorkflow | None = None,
        confirmation_workflow: ConfirmationWorkflow | None = None,
    ) -> None:
        self._location_workflow = location_workflow or LocationWorkflow(location_resolver)
        self._slot_workflow = slot_workflow or SlotUpdateWorkflow(self._location_workflow)
        self._confirmation_workflow = confirmation_workflow or ConfirmationWorkflow()

    def execute(
        self,
        action: DialogueAction,
        context: ConversationContext,
    ) -> DialogueExecutionResult:
        if isinstance(action, UpdateBookingSlotsAction):
            return self._slot_workflow.update_many(action, context)
        if isinstance(action, UpdatePickupAction):
            return self._slot_workflow.update_pickup(action, context)
        if isinstance(action, UpdateDestinationAction):
            return self._slot_workflow.update_destination(action, context)
        if isinstance(action, UpdateVehicleTypeAction):
            return self._slot_workflow.update_vehicle_type(action, context)
        if isinstance(action, SelectLocationAction):
            return self._location_workflow.select(action, context)
        if isinstance(action, RefineLocationAction):
            return self._location_workflow.refine(action, context)
        if isinstance(action, ChangeBookingFieldAction):
            return self._confirmation_workflow.change_field(action, context)
        if isinstance(action, ConfirmBookingAction):
            return self._confirmation_workflow.confirm(context)
        if isinstance(action, RejectConfirmationAction):
            return self._confirmation_workflow.reject(context)
        if isinstance(action, UnsupportedAction):
            message = None
            if action.reason == "location_detail_required":
                message = (
                    "Bạn vui lòng cung cấp địa chỉ cụ thể thay cho vị trí cá nhân "
                    "như nhà, công ty hoặc vị trí hiện tại."
                )
            return DialogueExecutionResult(
                context=context,
                outcome="invalid_action",
                message=message,
            )
        return DialogueExecutionResult(context=context, outcome="invalid_action")

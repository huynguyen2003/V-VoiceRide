from schemas import (
    ConversationContext,
    DeferredLocationResolution,
    DialogueState,
    PendingLocationResolution,
)

from dialogue.actions.models import RefineLocationAction, SelectLocationAction
from dialogue.locations import LocationResolver, booking_location_from_candidate
from dialogue.replies.templates import (
    clarify_location_message,
    invalid_location_choice_message,
    no_location_candidates_message,
)

from .context import (
    ExtractedBookingSlots,
    mark_draft_changed,
    next_collection_state,
)
from .result import DialogueExecutionResult


class LocationWorkflow:
    def __init__(self, resolver: LocationResolver | None = None) -> None:
        self._resolver = resolver

    def resolve_updates(
        self,
        context: ConversationContext,
        extracted: ExtractedBookingSlots,
    ) -> DialogueExecutionResult | None:
        if not self._resolver:
            return None

        for field_name in ("pickup", "destination"):
            original_text = getattr(extracted, field_name)
            if not original_text:
                continue
            object.__setattr__(extracted, field_name, None)
            result = self._resolve_text(context, field_name, original_text)
            if result:
                self._defer_remaining(context, extracted, field_name)
                return result
        return None

    def select(
        self,
        action: SelectLocationAction,
        context: ConversationContext,
    ) -> DialogueExecutionResult:
        pending = context.pending_location
        candidate_index = action.candidate_number - 1
        if not pending or not 0 <= candidate_index < len(pending.candidates):
            count = len(pending.candidates) if pending else 0
            message = (
                invalid_location_choice_message(count)
                if count
                else "Không có danh sách địa điểm đang chờ lựa chọn."
            )
            return DialogueExecutionResult(
                context=context,
                outcome="clarify_location",
                message=message,
            )

        selected = pending.candidates[candidate_index]
        selected_change = (pending.field_name, selected.display)
        setattr(
            context.slots,
            pending.field_name,
            booking_location_from_candidate(selected),
        )
        context.pending_location = None
        mark_draft_changed(context)

        deferred_result = self._resolve_next_deferred(context)
        if deferred_result:
            deferred_result.slot_changes.insert(0, selected_change)
            return deferred_result
        context.state = next_collection_state(context)
        return DialogueExecutionResult(
            context=context,
            slot_changes=[selected_change],
        )

    def refine(
        self,
        action: RefineLocationAction,
        context: ConversationContext,
    ) -> DialogueExecutionResult:
        pending = context.pending_location
        if not pending:
            return DialogueExecutionResult(context=context, outcome="invalid_action")
        field_name = pending.field_name
        context.pending_location = None
        result = self._resolve_text(context, field_name, action.query)
        if result:
            return result
        resolved_value = getattr(context.slots, field_name)
        resolved_change = (field_name, resolved_value.display)
        mark_draft_changed(context)
        deferred_result = self._resolve_next_deferred(context)
        if deferred_result:
            deferred_result.slot_changes.insert(0, resolved_change)
            return deferred_result
        context.state = next_collection_state(context)
        return DialogueExecutionResult(
            context=context,
            slot_changes=[resolved_change],
        )

    def _resolve_text(
        self,
        context: ConversationContext,
        field_name: str,
        original_text: str,
    ) -> DialogueExecutionResult | None:
        if not self._resolver:
            return None
        candidates = self._resolver.search(original_text)[:5]
        if not candidates:
            context.state = DialogueState.COLLECTING_DETAILS
            return DialogueExecutionResult(
                context=context,
                outcome="clarify_location",
                message=no_location_candidates_message(field_name, original_text),
            )
        if len(candidates) == 1:
            setattr(
                context.slots,
                field_name,
                booking_location_from_candidate(candidates[0]),
            )
            return None

        context.pending_location = PendingLocationResolution(
            field_name=field_name,
            original_text=original_text,
            candidates=candidates,
        )
        context.state = DialogueState.CLARIFYING_LOCATION
        return DialogueExecutionResult(
            context=context,
            outcome="clarify_location",
            message=clarify_location_message(field_name, original_text, candidates),
        )

    def _resolve_next_deferred(
        self,
        context: ConversationContext,
    ) -> DialogueExecutionResult | None:
        if not self._resolver:
            return None
        while context.deferred_locations:
            deferred = context.deferred_locations.pop(0)
            if getattr(context.slots, deferred.field_name):
                continue
            result = self._resolve_text(
                context,
                deferred.field_name,
                deferred.original_text,
            )
            if result:
                return result
        return None

    @staticmethod
    def _defer_remaining(
        context: ConversationContext,
        extracted: ExtractedBookingSlots,
        current_field_name: str,
    ) -> None:
        passed_current = False
        for field_name in ("pickup", "destination"):
            if field_name == current_field_name:
                passed_current = True
                continue
            if not passed_current:
                continue
            original_text = getattr(extracted, field_name)
            if original_text and not getattr(context.slots, field_name):
                context.deferred_locations.append(
                    DeferredLocationResolution(
                        field_name=field_name,
                        original_text=original_text,
                    )
                )
                object.__setattr__(extracted, field_name, None)

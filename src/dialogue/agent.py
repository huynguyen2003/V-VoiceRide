import unicodedata

from schemas import (
    ConversationContext,
    ConversationReply,
    ConversationTurn,
    DeferredLocationResolution,
    PendingLocationResolution,
)

from .context_tools import (
    ExtractedBookingSlots,
    confirm_booking,
    copy_context,
    detect_booking_slot_changes,
    get_missing_booking_fields,
    slot_display,
    update_booking_context,
)
from .change_field_interpreter import ChangeFieldSelectionInterpreter
from .extractors import BookingSlotExtractor
from .locations import (
    LocationResolver,
    booking_location_from_candidate,
)
from .location_reply_interpreter import PendingLocationReplyInterpreter
from .templates import (
    clarify_location_message,
    confirmation_declined_message,
    confirmed_message,
    confirmation_message,
    invalid_location_choice_message,
    missing_field_reply,
    no_location_candidates_message,
    with_slot_update_message,
)


class BookingDialogueAgent:
    """Dieu phoi cac tool nho de xu ly mot luot hoi thoai dat xe."""

    def __init__(
        self,
        slot_extractor: BookingSlotExtractor,
        location_resolver: LocationResolver | None = None,
        pending_location_interpreter: PendingLocationReplyInterpreter | None = None,
        change_field_interpreter: ChangeFieldSelectionInterpreter | None = None,
    ) -> None:
        self._slot_extractor = slot_extractor
        self._location_resolver = location_resolver
        self._pending_location_interpreter = pending_location_interpreter
        self._change_field_interpreter = change_field_interpreter

    def run(self, turn: ConversationTurn) -> ConversationReply:
        context = copy_context(turn)

        pending_reply = self._handle_pending_location_choice(context, turn)
        if pending_reply:
            return pending_reply

        declined_reopen_field = _requested_declined_confirmation_field_selection(
            context,
            turn.message,
            self._change_field_interpreter,
        )
        if declined_reopen_field:
            setattr(context.slots, declined_reopen_field, None)
            context.confirmed = False
            context.booking = None
            context.pending_location = None
            context.deferred_locations = []
            return self._reply_for_current_context(context, ExtractedBookingSlots(), [])

        extracted_slots = self._slot_extractor.extract(turn)
        slot_changes = detect_booking_slot_changes(context, extracted_slots)
        if context.confirmed and slot_changes:
            context.confirmed = False
            context.booking = None
        elif context.confirmed:
            reopened_field = _requested_confirmed_slot_reopen(turn.message)
            if reopened_field:
                setattr(context.slots, reopened_field, None)
                context.confirmed = False
                context.booking = None
                context.pending_location = None
                context.deferred_locations = []

        location_reply = self._resolve_extracted_locations(context, extracted_slots)
        if location_reply:
            return location_reply

        context = update_booking_context(context, extracted_slots)
        return self._reply_for_current_context(context, extracted_slots, slot_changes)

    def _reply_for_current_context(
        self,
        context: ConversationContext,
        extracted_slots: ExtractedBookingSlots,
        slot_changes,
    ) -> ConversationReply:
        missing_fields = get_missing_booking_fields(context)
        update_changes = [(change.field_name, change.new_value) for change in slot_changes]

        if not missing_fields and extracted_slots.rejects_confirmation:
            context.confirmed = False
            context.booking = None
            assistant_message = confirmation_declined_message()
            context.last_assistant_message = assistant_message
            return ConversationReply(
                session_id=context.session_id,
                assistant_message=assistant_message,
                context=context,
                missing_fields=[],
                reply_type="confirmation_declined",
                tts_text=assistant_message,
            )

        if not missing_fields and context.confirmed and context.booking:
            assistant_message = confirmed_message(context.booking)
            context.last_assistant_message = assistant_message
            return ConversationReply(
                session_id=context.session_id,
                assistant_message=assistant_message,
                context=context,
                missing_fields=[],
                reply_type="booking_confirmed",
                tts_text=assistant_message,
                ready_for_confirmation=True,
                confirmed=True,
            )

        if not missing_fields and extracted_slots.wants_confirmation:
            context = confirm_booking(context)
            assistant_message = with_slot_update_message(
                confirmed_message(context.booking),
                update_changes,
            )
            context.last_assistant_message = assistant_message
            return ConversationReply(
                session_id=context.session_id,
                assistant_message=assistant_message,
                context=context,
                missing_fields=[],
                reply_type="booking_confirmed",
                tts_text=assistant_message,
                ready_for_confirmation=True,
                confirmed=True,
            )

        if missing_fields:
            template = missing_field_reply(missing_fields[0])
            assistant_message = with_slot_update_message(template.message, update_changes)
            context.last_assistant_message = assistant_message
            return ConversationReply(
                session_id=context.session_id,
                assistant_message=assistant_message,
                context=context,
                missing_fields=missing_fields,
                reply_type=template.reply_type,
                audio_key=template.audio_key,
                tts_text=assistant_message,
            )

        assistant_message = with_slot_update_message(
            confirmation_message(context.slots),
            update_changes,
        )
        context.last_assistant_message = assistant_message
        return ConversationReply(
            session_id=context.session_id,
            assistant_message=assistant_message,
            context=context,
            missing_fields=[],
            reply_type="confirm_booking_details",
            tts_text=assistant_message,
            ready_for_confirmation=True,
        )

    def _handle_pending_location_choice(
        self,
        context: ConversationContext,
        turn: ConversationTurn,
    ) -> ConversationReply | None:
        pending_location = context.pending_location
        if not pending_location:
            return None

        selected_index = None
        refined_text = None
        if self._pending_location_interpreter:
            interpreted_reply = self._pending_location_interpreter.interpret(
                turn.message,
                pending_location,
            )
            if interpreted_reply.action == "select":
                selected_index = interpreted_reply.selected_index
            elif interpreted_reply.action == "refine":
                refined_text = interpreted_reply.refined_text
        if selected_index is None or not 0 <= selected_index < len(pending_location.candidates):
            if refined_text:
                context.pending_location = None
                reply = self._resolve_location_text(
                    context,
                    pending_location.field_name,
                    refined_text,
                )
                if reply:
                    return reply

                deferred_reply = self._resolve_next_deferred_location(context)
                if deferred_reply:
                    return deferred_reply

                return self._reply_for_current_context(
                    context,
                    ExtractedBookingSlots(),
                    [],
                )

            assistant_message = invalid_location_choice_message(len(pending_location.candidates))
            context.last_assistant_message = assistant_message
            return ConversationReply(
                session_id=context.session_id,
                assistant_message=assistant_message,
                context=context,
                missing_fields=get_missing_booking_fields(context),
                reply_type="clarify_location",
                tts_text=assistant_message,
            )

        selected_candidate = pending_location.candidates[selected_index]
        setattr(
            context.slots,
            pending_location.field_name,
            booking_location_from_candidate(selected_candidate),
        )
        context.pending_location = None

        deferred_reply = self._resolve_next_deferred_location(context)
        if deferred_reply:
            return deferred_reply

        return self._reply_for_current_context(
            context,
            ExtractedBookingSlots(),
            [],
        )

    def _resolve_extracted_locations(
        self,
        context: ConversationContext,
        extracted_slots: ExtractedBookingSlots,
    ) -> ConversationReply | None:
        if not self._location_resolver:
            return None

        for field_name in ["pickup", "destination"]:
            original_text = getattr(extracted_slots, field_name)
            if not original_text:
                continue
            if _is_current_location_value(context, field_name, original_text):
                object.__setattr__(extracted_slots, field_name, None)
                continue

            object.__setattr__(extracted_slots, field_name, None)
            reply = self._resolve_location_text(context, field_name, original_text)
            if reply:
                self._defer_remaining_locations(context, extracted_slots, field_name)
                return reply

        return None

    def _resolve_next_deferred_location(
        self,
        context: ConversationContext,
    ) -> ConversationReply | None:
        if not self._location_resolver or not context.deferred_locations:
            return None

        while context.deferred_locations:
            deferred_location = context.deferred_locations.pop(0)
            if not _should_resolve_queued_location(
                context,
                deferred_location.field_name,
                deferred_location.original_text,
            ):
                continue

            reply = self._resolve_location_text(
                context,
                deferred_location.field_name,
                deferred_location.original_text,
            )
            if reply:
                return reply

        return None

    def _resolve_location_text(
        self,
        context: ConversationContext,
        field_name: str,
        original_text: str,
    ) -> ConversationReply | None:
        if not self._location_resolver:
            return None

        candidates = self._location_resolver.search(original_text)[:5]
        if not candidates:
            assistant_message = no_location_candidates_message(field_name, original_text)
            context.last_assistant_message = assistant_message
            return ConversationReply(
                session_id=context.session_id,
                assistant_message=assistant_message,
                context=context,
                missing_fields=get_missing_booking_fields(context),
                reply_type="clarify_location",
                tts_text=assistant_message,
            )

        if len(candidates) == 1:
            setattr(context.slots, field_name, booking_location_from_candidate(candidates[0]))
            return None

        context.pending_location = PendingLocationResolution(
            field_name=field_name,
            original_text=original_text,
            candidates=candidates,
        )
        assistant_message = clarify_location_message(field_name, original_text, candidates)
        context.last_assistant_message = assistant_message
        return ConversationReply(
            session_id=context.session_id,
            assistant_message=assistant_message,
            context=context,
            missing_fields=get_missing_booking_fields(context),
            reply_type="clarify_location",
            tts_text=assistant_message,
        )

    def _defer_remaining_locations(
        self,
        context: ConversationContext,
        extracted_slots: ExtractedBookingSlots,
        current_field_name: str,
    ) -> None:
        should_defer = False
        for field_name in ["pickup", "destination"]:
            if field_name == current_field_name:
                should_defer = True
                continue
            if not should_defer:
                continue

            original_text = getattr(extracted_slots, field_name)
            if not original_text:
                continue
            if not _should_resolve_queued_location(context, field_name, original_text):
                object.__setattr__(extracted_slots, field_name, None)
                continue

            context.deferred_locations.append(
                DeferredLocationResolution(
                    field_name=field_name,
                    original_text=original_text,
                )
            )
            object.__setattr__(extracted_slots, field_name, None)


def _is_current_location_value(
    context: ConversationContext,
    field_name: str,
    extracted_value: str,
) -> bool:
    current_value = getattr(context.slots, field_name)
    return _normalize_location_text(slot_display(current_value)) == _normalize_location_text(
        extracted_value
    )


def _normalize_location_text(value: str) -> str:
    without_marks = "".join(
        character
        for character in unicodedata.normalize("NFD", value.casefold())
        if unicodedata.category(character) != "Mn"
    )
    without_marks = without_marks.replace("đ", "d").replace("Ä‘", "d")
    return " ".join(without_marks.split())


def _should_resolve_queued_location(
    context: ConversationContext,
    field_name: str,
    original_text: str,
) -> bool:
    if not original_text:
        return False
    if getattr(context.slots, field_name):
        return False
    return not _is_current_location_value(context, field_name, original_text)


def _requested_confirmed_slot_reopen(message: str) -> str | None:
    text = _normalize_location_text(message)
    wants_change = any(keyword in text for keyword in ["doi", "sua", "cap nhat", "huy"])
    if not wants_change:
        return None

    if any(
        keyword in text
        for keyword in [
            "diem don",
            "dia diem don",
            "noi don",
            "cho don",
            "pickup",
        ]
    ):
        return "pickup"
    if any(
        keyword in text
        for keyword in [
            "diem den",
            "dia diem den",
            "noi den",
            "destination",
        ]
    ):
        return "destination"
    if any(keyword in text for keyword in ["loai xe", "kieu xe", "vehicle"]):
        return "vehicle_type"

    return None


def _requested_declined_confirmation_field_selection(
    context: ConversationContext,
    message: str,
    interpreter: ChangeFieldSelectionInterpreter | None,
) -> str | None:
    if not _is_change_selection_prompt(context.last_assistant_message):
        return None
    if not interpreter:
        return None
    interpreted_reply = interpreter.interpret(message)
    if interpreted_reply.action == "select_field":
        return interpreted_reply.field_name
    return None


def _is_change_selection_prompt(message: str | None) -> bool:
    if not message:
        return False
    text = _normalize_location_text(message)
    return "muon thay doi thong tin nao" in text

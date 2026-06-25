from dataclasses import asdict
import logging
from time import perf_counter

from fastapi import APIRouter, HTTPException

from core import log_event
from dialogue import create_booking_dialogue_service
from schemas import (
    ConversationContext,
    ConversationReply,
    ConversationTurn,
    SpeechAudio,
    SpeechText,
    VoiceConversationReply,
    VoiceConversationTurn,
)
from speech import (
    create_speech_to_text_service,
    create_text_to_speech_service,
    is_speech_to_text_enabled,
    is_text_to_speech_enabled,
)

router = APIRouter(prefix="/conversation", tags=["conversation"])
logger = logging.getLogger(__name__)


@router.post("/chat")
def chat(turn: ConversationTurn) -> dict[str, object]:
    started_at = perf_counter()
    state_before = _context_state(turn.context)
    log_event(
        logger,
        "conversation_turn_received",
        "Conversation chat turn received",
        session_id=turn.session_id,
        channel="chat",
        state_before=state_before,
        user_message=turn.message,
    )

    try:
        reply = create_booking_dialogue_service().handle_turn(turn)
    except Exception as exc:
        _log_turn_failed(turn.session_id, "chat", state_before, started_at)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    _attach_tts_audio(reply)
    _log_turn_completed(reply, "chat", started_at, state_before)
    return asdict(reply)


@router.post("/voice")
def voice(turn: VoiceConversationTurn) -> dict[str, object]:
    if not is_speech_to_text_enabled():
        raise HTTPException(status_code=503, detail="STT đang bị tắt bởi STT_ENABLED=false.")

    started_at = perf_counter()
    state_before = _context_state(turn.context)
    log_event(
        logger,
        "conversation_turn_received",
        "Conversation voice turn received",
        session_id=turn.session_id,
        channel="voice",
        state_before=state_before,
        mime_type=turn.mime_type,
        language=turn.language,
    )

    try:
        speech_text = create_speech_to_text_service().transcribe(
            SpeechAudio(
                session_id=turn.session_id,
                audio_base64=turn.audio_base64,
                audio_path=turn.audio_path,
                mime_type=turn.mime_type,
                language=turn.language,
            )
        )
        log_event(
            logger,
            "stt_completed",
            "Speech transcription completed",
            session_id=turn.session_id,
            channel="voice",
            provider=speech_text.provider,
            stt_latency_ms=speech_text.latency_ms,
            transcript=speech_text.text,
            language=speech_text.language,
        )
        conversation_reply = create_booking_dialogue_service().handle_turn(
            ConversationTurn(
                session_id=turn.session_id,
                message=speech_text.text,
                context=turn.context,
            )
        )
    except Exception as exc:
        _log_turn_failed(turn.session_id, "voice", state_before, started_at)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    _attach_tts_audio(conversation_reply)
    _log_turn_completed(conversation_reply, "voice", started_at, state_before)
    return asdict(
        VoiceConversationReply(
            speech_text=speech_text,
            conversation_reply=conversation_reply,
        )
    )


def _attach_tts_audio(reply: ConversationReply) -> None:
    if not reply.tts_text or not is_text_to_speech_enabled():
        return

    try:
        reply.tts_audio = create_text_to_speech_service().synthesize(
            SpeechText(
                session_id=reply.session_id,
                text=reply.tts_text,
                language="vi",
                speaker="assistant",
            )
        )
    except Exception:
        reply.tts_audio = None
        log_event(
            logger,
            "tts_failed",
            "TTS synthesis failed for conversation reply.",
            level=logging.WARNING,
            exc_info=True,
            session_id=reply.session_id,
            tts_text=reply.tts_text,
        )


def _log_turn_completed(
    reply: ConversationReply,
    channel: str,
    started_at: float,
    state_before: str | None,
) -> None:
    booking_id = reply.context.booking.booking_id if reply.context.booking else None
    log_event(
        logger,
        "conversation_turn_completed",
        "Conversation turn completed",
        session_id=reply.session_id,
        channel=channel,
        state_before=state_before,
        state_after=reply.context.state.value,
        reply_type=reply.reply_type,
        missing_fields=reply.missing_fields,
        ready_for_confirmation=reply.ready_for_confirmation,
        confirmed=reply.confirmed,
        booking_id=booking_id,
        assistant_message=reply.assistant_message,
        duration_ms=_elapsed_ms(started_at),
    )


def _log_turn_failed(
    session_id: str,
    channel: str,
    state_before: str | None,
    started_at: float,
) -> None:
    log_event(
        logger,
        "conversation_turn_failed",
        f"Conversation {channel} turn failed",
        level=logging.ERROR,
        exc_info=True,
        session_id=session_id,
        channel=channel,
        state_before=state_before,
        duration_ms=_elapsed_ms(started_at),
    )


def _context_state(context: ConversationContext | None) -> str | None:
    return context.state.value if context else None


def _elapsed_ms(started_at: float) -> int:
    return round((perf_counter() - started_at) * 1000)

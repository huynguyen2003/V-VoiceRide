import base64
from dataclasses import asdict
import logging
from time import perf_counter

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth.dependencies import require_user, verify_csrf
from core import log_event, record_metric
from database.conversation_store import ConversationPersistenceError, ConversationStore
from database.models import User
from database.session import get_session
from dialogue import create_booking_dialogue_service
from schemas import (
    ChatRequest,
    ConversationContext,
    ConversationReply,
    ConversationTurn,
    SpeechAudio,
    SpeechText,
    VoiceConversationReply,
    VoiceRequest,
)
from speech import (
    create_speech_to_text_service,
    create_text_to_speech_service,
    is_speech_to_text_enabled,
    is_text_to_speech_enabled,
)

router = APIRouter(prefix="/conversation", tags=["conversation"])
logger = logging.getLogger(__name__)


@router.get("/sessions")
def sessions(
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
) -> dict[str, object]:
    store = ConversationStore(db)
    items = []
    for session in store.list_sessions(user.id):
        context = store.load_context(user.id, session.client_session_id)
        turns = store.list_turns(user.id, session.client_session_id)
        first_user_turn = next((turn for turn in turns if turn.role == "user"), None)
        items.append(
            {
                "session_id": session.client_session_id,
                "title": _conversation_title(first_user_turn.text if first_user_turn else None),
                "created_at": session.created_at.isoformat(),
                "updated_at": session.updated_at.isoformat(),
                "context": asdict(context),
                "messages": [
                    {
                        "role": turn.role,
                        "text": turn.text,
                        "created_at": turn.created_at.isoformat(),
                    }
                    for turn in turns
                ],
            }
        )
    return {"sessions": items}


@router.post("/chat", dependencies=[Depends(verify_csrf)])
def chat(
    payload: ChatRequest,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
) -> dict[str, object]:
    started_at = perf_counter()
    store = ConversationStore(db)
    context = store.load_context(user.id, payload.session_id)
    state_before = _context_state(context)
    turn = ConversationTurn(
        session_id=payload.session_id,
        message=payload.message,
        context=context,
    )
    log_event(
        logger,
        "conversation_turn_received",
        "Conversation chat turn received",
        session_id=turn.session_id,
        channel="chat",
        state_before=state_before,
        user_message=turn.message,
        user_id=user.id,
    )

    try:
        reply = create_booking_dialogue_service().handle_turn(turn)
        _attach_tts_audio(reply, channel="chat", user_id=user.id)
        store.save_reply(
            user_id=user.id,
            client_session_id=payload.session_id,
            user_text=payload.message,
            reply=reply,
        )
    except ConversationPersistenceError as exc:
        _log_turn_failed(turn.session_id, "chat", state_before, started_at)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except Exception as exc:
        _log_turn_failed(turn.session_id, "chat", state_before, started_at)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    _log_turn_completed(reply, "chat", started_at, state_before)
    return asdict(reply)


@router.post("/voice", dependencies=[Depends(verify_csrf)])
def voice(
    payload: VoiceRequest,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
) -> dict[str, object]:
    if not is_speech_to_text_enabled():
        raise HTTPException(status_code=503, detail="STT đang bị tắt bởi STT_ENABLED=false.")

    started_at = perf_counter()
    store = ConversationStore(db)
    context = store.load_context(user.id, payload.session_id)
    state_before = _context_state(context)
    log_event(
        logger,
        "conversation_turn_received",
        "Conversation voice turn received",
        session_id=payload.session_id,
        channel="voice",
        state_before=state_before,
        mime_type=payload.mime_type,
        language=payload.language,
        user_id=user.id,
    )

    try:
        speech_text = create_speech_to_text_service().transcribe(
            SpeechAudio(
                session_id=payload.session_id,
                audio_base64=payload.audio_base64,
                audio_path=payload.audio_path,
                mime_type=payload.mime_type,
                language=payload.language,
            )
        )
        log_event(
            logger,
            "stt_completed",
            "Speech transcription completed",
            session_id=payload.session_id,
            channel="voice",
            provider=speech_text.provider,
            stt_latency_ms=speech_text.latency_ms,
            transcript=speech_text.text,
            language=speech_text.language,
            user_id=user.id,
        )
        record_metric(
            "stt_completed",
            module="stt",
            session_id=payload.session_id,
            user_id=user.id,
            stt_provider=speech_text.provider,
            stt_latency_ms=speech_text.latency_ms,
            audio_size_bytes=_audio_size_bytes(payload.audio_base64),
            transcript_chars=len(speech_text.text),
            transcript_words=len(speech_text.text.split()),
            empty_transcript=not bool(speech_text.text.strip()),
            stt_error=False,
        )
        conversation_reply = create_booking_dialogue_service().handle_turn(
            ConversationTurn(
                session_id=payload.session_id,
                message=speech_text.text,
                context=context,
            )
        )
        _attach_tts_audio(conversation_reply, channel="voice", user_id=user.id)
        store.save_reply(
            user_id=user.id,
            client_session_id=payload.session_id,
            user_text=speech_text.text,
            reply=conversation_reply,
        )
    except ConversationPersistenceError as exc:
        _log_turn_failed(payload.session_id, "voice", state_before, started_at)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except Exception as exc:
        _log_turn_failed(payload.session_id, "voice", state_before, started_at)
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    _log_turn_completed(conversation_reply, "voice", started_at, state_before)
    return asdict(
        VoiceConversationReply(
            speech_text=speech_text,
            conversation_reply=conversation_reply,
        )
    )


def _attach_tts_audio(
    reply: ConversationReply,
    *,
    channel: str,
    user_id: int,
) -> None:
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
        if reply.tts_audio is not None:
            log_event(
                logger,
                "tts_completed",
                "TTS synthesis completed for conversation reply.",
                session_id=reply.session_id,
                channel=channel,
                provider=reply.tts_audio.provider,
                tts_latency_ms=reply.tts_audio.latency_ms,
                tts_audio_size_bytes=reply.tts_audio.audio_size_bytes,
                tts_mime_type=reply.tts_audio.mime_type,
                tts_audio_duration_sec=reply.tts_audio.audio_duration_sec,
                tts_real_time_factor=reply.tts_audio.real_time_factor,
                tts_text_chars=len(reply.tts_text),
                tts_text_words=len(reply.tts_text.split()),
                user_id=user_id,
            )
    except Exception as exc:
        reply.tts_audio = None
        record_metric(
            "tts_failed",
            module="tts",
            session_id=reply.session_id,
            channel=channel,
            tts_error_type=exc.__class__.__name__,
            tts_text_chars=len(reply.tts_text),
            tts_text_words=len(reply.tts_text.split()),
        )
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
    duration_ms = _elapsed_ms(started_at)
    fields = {
        "module": "chat",
        "session_id": reply.session_id,
        "channel": channel,
        "state_before": state_before,
        "state_after": reply.context.state.value,
        "reply_type": reply.reply_type,
        "missing_fields": reply.missing_fields,
        "ready_for_confirmation": reply.ready_for_confirmation,
        "confirmed": reply.confirmed,
        "booking_id": booking_id,
        "booking_created": bool(reply.confirmed and reply.context.booking),
        "server_duration_ms": duration_ms,
    }
    record_metric("conversation_turn_completed", **fields)
    log_event(
        logger,
        "conversation_turn_completed",
        "Conversation turn completed",
        **fields,
        assistant_message=reply.assistant_message,
    )


def _log_turn_failed(
    session_id: str,
    channel: str,
    state_before: str | None,
    started_at: float,
) -> None:
    duration_ms = _elapsed_ms(started_at)
    record_metric(
        "conversation_turn_failed",
        module="chat",
        session_id=session_id,
        channel=channel,
        state_before=state_before,
        server_duration_ms=duration_ms,
    )
    log_event(
        logger,
        "conversation_turn_failed",
        f"Conversation {channel} turn failed",
        level=logging.ERROR,
        exc_info=True,
        session_id=session_id,
        channel=channel,
        state_before=state_before,
        duration_ms=duration_ms,
    )


def _context_state(context: ConversationContext | None) -> str | None:
    return context.state.value if context else None


def _conversation_title(text: str | None) -> str:
    if not text:
        return "Đoạn chat chưa có tin nhắn"
    normalized = " ".join(text.split())
    if len(normalized) <= 48:
        return normalized
    return f"{normalized[:45]}..."


def _elapsed_ms(started_at: float) -> int:
    return round((perf_counter() - started_at) * 1000)


def _audio_size_bytes(audio_base64: str | None) -> int | None:
    if not audio_base64:
        return None
    try:
        return len(base64.b64decode(audio_base64))
    except Exception:
        return None

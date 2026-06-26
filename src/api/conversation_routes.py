from dataclasses import asdict
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth.dependencies import require_user, verify_csrf
from database.conversation_store import ConversationPersistenceError, ConversationStore
from database.models import User
from database.session import get_session
from dialogue import create_booking_dialogue_service
from schemas import (
    ChatRequest,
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


@router.post("/chat", dependencies=[Depends(verify_csrf)])
def chat(
    payload: ChatRequest,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
) -> dict[str, object]:
    store = ConversationStore(db)
    context = store.load_context(user.id, payload.session_id)
    turn = ConversationTurn(
        session_id=payload.session_id,
        message=payload.message,
        context=context,
    )

    try:
        reply = create_booking_dialogue_service().handle_turn(turn)
        _attach_tts_audio(reply)
        store.save_reply(
            user_id=user.id,
            client_session_id=payload.session_id,
            user_text=payload.message,
            reply=reply,
        )
    except ConversationPersistenceError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return asdict(reply)


@router.post("/voice", dependencies=[Depends(verify_csrf)])
def voice(
    payload: VoiceRequest,
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
) -> dict[str, object]:
    if not is_speech_to_text_enabled():
        raise HTTPException(status_code=503, detail="STT đang bị tắt bởi STT_ENABLED=false.")

    store = ConversationStore(db)
    context = store.load_context(user.id, payload.session_id)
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
        conversation_reply = create_booking_dialogue_service().handle_turn(
            ConversationTurn(
                session_id=payload.session_id,
                message=speech_text.text,
                context=context,
            )
        )
        _attach_tts_audio(conversation_reply)
        store.save_reply(
            user_id=user.id,
            client_session_id=payload.session_id,
            user_text=speech_text.text,
            reply=conversation_reply,
        )
    except ConversationPersistenceError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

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
        logger.warning("TTS synthesis failed for conversation reply.", exc_info=True)

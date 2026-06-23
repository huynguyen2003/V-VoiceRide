from dataclasses import asdict
import logging

from fastapi import APIRouter, HTTPException

from dialogue import create_booking_dialogue_service
from schemas import (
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
    try:
        reply = create_booking_dialogue_service().handle_turn(turn)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    _attach_tts_audio(reply)
    return asdict(reply)


@router.post("/voice")
def voice(turn: VoiceConversationTurn) -> dict[str, object]:
    if not is_speech_to_text_enabled():
        raise HTTPException(status_code=503, detail="STT đang bị tắt bởi STT_ENABLED=false.")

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
        conversation_reply = create_booking_dialogue_service().handle_turn(
            ConversationTurn(
                session_id=turn.session_id,
                message=speech_text.text,
                context=turn.context,
            )
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    _attach_tts_audio(conversation_reply)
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

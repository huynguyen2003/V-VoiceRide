from dataclasses import asdict

from fastapi import APIRouter, HTTPException

from dialogue import create_booking_dialogue_service
from schemas import ConversationTurn, SpeechAudio, VoiceConversationReply, VoiceConversationTurn
from speech import create_speech_to_text_service

router = APIRouter(prefix="/conversation", tags=["conversation"])


@router.post("/chat")
def chat(turn: ConversationTurn) -> dict[str, object]:
    try:
        reply = create_booking_dialogue_service().handle_turn(turn)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return asdict(reply)


@router.post("/voice")
def voice(turn: VoiceConversationTurn) -> dict[str, object]:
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

    return asdict(
        VoiceConversationReply(
            speech_text=speech_text,
            conversation_reply=conversation_reply,
        )
    )

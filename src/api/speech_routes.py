from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException

from auth.dependencies import require_user, verify_csrf
from database.models import User
from schemas import SpeechAudio, SpeechText
from speech import (
    create_speech_to_text_service,
    create_text_to_speech_service,
    is_speech_to_text_enabled,
    is_text_to_speech_enabled,
)

router = APIRouter(prefix="/speech", tags=["speech"])


@router.post("/transcribe", dependencies=[Depends(verify_csrf)])
def transcribe(
    speech_audio: SpeechAudio,
    _user: User = Depends(require_user),
) -> dict[str, object]:
    if not is_speech_to_text_enabled():
        raise HTTPException(status_code=503, detail="STT đang bị tắt bởi STT_ENABLED=false.")

    try:
        speech_text = create_speech_to_text_service().transcribe(speech_audio)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return asdict(speech_text)


@router.post("/synthesize", dependencies=[Depends(verify_csrf)])
def synthesize(
    speech_text: SpeechText,
    _user: User = Depends(require_user),
) -> dict[str, object]:
    if not is_text_to_speech_enabled():
        raise HTTPException(status_code=503, detail="TTS đang bị tắt bởi TTS_ENABLED=false.")

    try:
        speech_audio = create_text_to_speech_service().synthesize(speech_text)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return asdict(speech_audio)

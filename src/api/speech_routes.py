import base64
from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException

from auth.dependencies import require_user, verify_csrf
from core import record_metric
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
        record_metric(
            "stt_failed",
            module="stt",
            session_id=speech_audio.session_id,
            stt_error=True,
            stt_error_type=exc.__class__.__name__,
        )
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    record_metric(
        "stt_completed",
        module="stt",
        session_id=speech_audio.session_id,
        stt_provider=speech_text.provider,
        stt_latency_ms=speech_text.latency_ms,
        audio_size_bytes=_audio_size_bytes(speech_audio.audio_base64),
        transcript_chars=len(speech_text.text),
        transcript_words=len(speech_text.text.split()),
        empty_transcript=not bool(speech_text.text.strip()),
        stt_error=False,
    )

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


def _audio_size_bytes(audio_base64: str | None) -> int | None:
    if not audio_base64:
        return None
    try:
        return len(base64.b64decode(audio_base64))
    except Exception:
        return None

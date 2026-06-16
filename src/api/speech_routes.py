from dataclasses import asdict

from fastapi import APIRouter, HTTPException

from schemas import SpeechAudio, SpeechText
from speech import create_speech_to_text_service, create_text_to_speech_service

router = APIRouter(prefix="/speech", tags=["speech"])


@router.post("/transcribe")
def transcribe(speech_audio: SpeechAudio) -> dict[str, object]:
    try:
        speech_text = create_speech_to_text_service().transcribe(speech_audio)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return asdict(speech_text)


@router.post("/synthesize")
def synthesize(speech_text: SpeechText) -> dict[str, object]:
    try:
        speech_audio = create_text_to_speech_service().synthesize(speech_text)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return asdict(speech_audio)

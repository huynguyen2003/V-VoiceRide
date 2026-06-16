from dataclasses import asdict

from fastapi import APIRouter, HTTPException

from dialogue import create_booking_dialogue_service
from schemas import ConversationTurn

router = APIRouter(prefix="/conversation", tags=["conversation"])


@router.post("/chat")
def chat(turn: ConversationTurn) -> dict[str, object]:
    try:
        reply = create_booking_dialogue_service().handle_turn(turn)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return asdict(reply)

from fastapi.testclient import TestClient

import api.conversation_routes as conversation_routes
from app import app
from schemas import ConversationContext, ConversationReply, ConversationSlots, ConversationTurn


class FakeBookingDialogueService:
    def handle_turn(self, turn: ConversationTurn) -> ConversationReply:
        context = ConversationContext(
            session_id=turn.session_id,
            slots=ConversationSlots(
                pickup="VinUni",
                destination="Bệnh viện Bạch Mai",
                vehicle_type="xe 4 chỗ",
            ),
            last_assistant_message=(
                "Bạn muốn đặt xe 4 chỗ từ VinUni đến Bệnh viện Bạch Mai. "
                "Bạn xác nhận đặt xe chứ?"
            ),
        )
        return ConversationReply(
            session_id=turn.session_id,
            assistant_message=context.last_assistant_message or "",
            context=context,
            missing_fields=[],
            reply_type="confirm_booking_details",
            tts_text=context.last_assistant_message,
            ready_for_confirmation=True,
        )


def test_conversation_chat_endpoint_updates_booking_context(monkeypatch) -> None:
    monkeypatch.setattr(
        conversation_routes,
        "create_booking_dialogue_service",
        lambda: FakeBookingDialogueService(),
    )
    client = TestClient(app)

    response = client.post(
        "/conversation/chat",
        json={
            "session_id": "session-1",
            "message": "Tôi muốn đặt xe từ VinUni đến Bệnh viện Bạch Mai bằng xe 4 chỗ",
            "context": None,
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["context"]["slots"] == {
        "pickup": "VinUni",
        "destination": "Bệnh viện Bạch Mai",
        "vehicle_type": "xe 4 chỗ",
    }
    assert data["reply_type"] == "confirm_booking_details"
    assert data["audio_key"] is None
    assert data["tts_text"] == data["assistant_message"]
    assert data["ready_for_confirmation"] is True
    assert data["confirmed"] is False

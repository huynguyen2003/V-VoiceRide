from fastapi.testclient import TestClient

import api.conversation_routes as conversation_routes
from app import app
from schemas import ConversationContext, ConversationReply, ConversationSlots, ConversationTurn
from schemas import SpeechAudio, SpeechText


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


class FakeSpeechToTextService:
    def transcribe(self, speech_audio: SpeechAudio) -> SpeechText:
        return SpeechText(
            session_id=speech_audio.session_id,
            text="Đưa tôi đến Bệnh viện Bạch Mai",
            language=speech_audio.language,
            speaker="user",
            provider="fake-stt",
            latency_ms=12,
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


def test_conversation_voice_endpoint_transcribes_then_updates_context(monkeypatch) -> None:
    monkeypatch.setattr(
        conversation_routes,
        "create_speech_to_text_service",
        lambda: FakeSpeechToTextService(),
    )
    monkeypatch.setattr(
        conversation_routes,
        "create_booking_dialogue_service",
        lambda: FakeBookingDialogueService(),
    )
    client = TestClient(app)

    response = client.post(
        "/conversation/voice",
        json={
            "session_id": "session-voice-1",
            "audio_base64": "ZHVtbXk=",
            "mime_type": "audio/webm",
            "language": "vi",
            "context": None,
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["speech_text"] == {
        "session_id": "session-voice-1",
        "text": "Đưa tôi đến Bệnh viện Bạch Mai",
        "language": "vi",
        "speaker": "user",
        "is_final": True,
        "provider": "fake-stt",
        "latency_ms": 12,
    }
    assert data["conversation_reply"]["session_id"] == "session-voice-1"
    assert data["conversation_reply"]["context"]["slots"] == {
        "pickup": "VinUni",
        "destination": "Bệnh viện Bạch Mai",
        "vehicle_type": "xe 4 chỗ",
    }
    assert data["conversation_reply"]["reply_type"] == "confirm_booking_details"

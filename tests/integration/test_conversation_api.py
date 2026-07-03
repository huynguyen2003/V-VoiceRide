import api.conversation_routes as conversation_routes
from schemas import ConversationContext, ConversationReply, ConversationSlots, ConversationTurn
from schemas import MockBooking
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


class FakeTextToSpeechService:
    def synthesize(self, speech_text: SpeechText) -> SpeechAudio:
        return SpeechAudio(
            session_id=speech_text.session_id,
            audio_base64="ZmFrZS1hdWRpbw==",
            mime_type="audio/mpeg",
            language=speech_text.language,
            provider="fake-tts",
            latency_ms=7,
            audio_size_bytes=10,
        )


class FailingTextToSpeechService:
    def synthesize(self, speech_text: SpeechText) -> SpeechAudio:
        raise RuntimeError("tts unavailable")


class FakeConfirmedBookingDialogueService:
    def handle_turn(self, turn: ConversationTurn) -> ConversationReply:
        booking = MockBooking(
            booking_id="BK-12345678",
            pickup="VinUni",
            destination="Bệnh viện Bạch Mai",
            vehicle_type="xe 4 chỗ",
        )
        context = ConversationContext(
            session_id=turn.session_id,
            slots=ConversationSlots(
                pickup=booking.pickup,
                destination=booking.destination,
                vehicle_type=booking.vehicle_type,
            ),
            last_assistant_message="Booking mock đã được tạo.",
            confirmed=True,
            booking=booking,
        )
        return ConversationReply(
            session_id=turn.session_id,
            assistant_message=context.last_assistant_message or "",
            context=context,
            missing_fields=[],
            reply_type="booking_confirmed",
            tts_text=context.last_assistant_message,
            ready_for_confirmation=True,
            confirmed=True,
        )


def patch_fake_tts(monkeypatch) -> None:
    monkeypatch.setattr(
        conversation_routes,
        "create_text_to_speech_service",
        lambda: FakeTextToSpeechService(),
    )


def test_conversation_chat_endpoint_keeps_text_when_tts_fails(monkeypatch, user_client) -> None:
    monkeypatch.setenv("TTS_ENABLED", "true")
    monkeypatch.setattr(
        conversation_routes,
        "create_text_to_speech_service",
        lambda: FailingTextToSpeechService(),
    )
    monkeypatch.setattr(
        conversation_routes,
        "create_booking_dialogue_service",
        lambda: FakeBookingDialogueService(),
    )
    client = user_client

    response = client.post(
        "/conversation/chat",
        json={
            "session_id": "session-1",
            "message": "Tôi muốn đặt xe từ VinUni đến Bệnh viện Bạch Mai bằng xe 4 chỗ",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["assistant_message"]
    assert data["tts_text"] == data["assistant_message"]
    assert data["tts_audio"] is None


def test_conversation_chat_endpoint_updates_booking_context(monkeypatch, user_client) -> None:
    monkeypatch.setenv("TTS_ENABLED", "true")
    patch_fake_tts(monkeypatch)
    monkeypatch.setattr(
        conversation_routes,
        "create_booking_dialogue_service",
        lambda: FakeBookingDialogueService(),
    )
    client = user_client

    response = client.post(
        "/conversation/chat",
        json={
            "session_id": "session-1",
            "message": "Tôi muốn đặt xe từ VinUni đến Bệnh viện Bạch Mai bằng xe 4 chỗ",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["context"]["slots"] == {
        "pickup": "VinUni",
        "destination": "Bệnh viện Bạch Mai",
        "vehicle_type": "xe 4 chỗ",
    }
    assert data["context"]["booking"] is None
    assert data["reply_type"] == "confirm_booking_details"
    assert data["audio_key"] is None
    assert data["tts_text"] == data["assistant_message"]
    assert data["tts_audio"] == {
        "session_id": "session-1",
        "audio_base64": "ZmFrZS1hdWRpbw==",
        "audio_path": None,
        "mime_type": "audio/mpeg",
        "language": "vi",
        "provider": "fake-tts",
        "latency_ms": 7,
        "audio_size_bytes": 10,
        "audio_duration_sec": None,
        "real_time_factor": None,
    }
    assert data["ready_for_confirmation"] is True
    assert data["confirmed"] is False


def test_conversation_sessions_returns_user_history(monkeypatch, user_client) -> None:
    monkeypatch.setenv("TTS_ENABLED", "false")
    monkeypatch.setattr(
        conversation_routes,
        "create_booking_dialogue_service",
        lambda: FakeBookingDialogueService(),
    )

    user_client.post(
        "/conversation/chat",
        json={
            "session_id": "history-session-1",
            "message": "Tôi muốn đặt xe từ VinUni đến Bạch Mai",
        },
    )
    user_client.post(
        "/conversation/chat",
        json={
            "session_id": "history-session-2",
            "message": "Đặt xe từ Mỹ Đình đến VinUni",
        },
    )

    response = user_client.get("/conversation/sessions")

    assert response.status_code == 200
    sessions = response.json()["sessions"]
    session_ids = [session["session_id"] for session in sessions]
    assert "history-session-1" in session_ids
    assert "history-session-2" in session_ids

    first_session = next(
        session for session in sessions if session["session_id"] == "history-session-1"
    )
    assert first_session["title"] == "Tôi muốn đặt xe từ VinUni đến Bạch Mai"
    assert first_session["context"]["slots"]["pickup"] == "VinUni"
    assert [message["role"] for message in first_session["messages"]] == ["user", "assistant"]
    assert first_session["messages"][0]["text"] == "Tôi muốn đặt xe từ VinUni đến Bạch Mai"


def test_conversation_voice_endpoint_transcribes_then_updates_context(monkeypatch, user_client) -> None:
    monkeypatch.setenv("STT_ENABLED", "true")
    monkeypatch.setenv("TTS_ENABLED", "true")
    patch_fake_tts(monkeypatch)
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
    client = user_client

    response = client.post(
        "/conversation/voice",
        json={
            "session_id": "session-voice-1",
            "audio_base64": "ZHVtbXk=",
            "mime_type": "audio/webm",
            "language": "vi",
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
    assert data["conversation_reply"]["context"]["booking"] is None
    assert data["conversation_reply"]["reply_type"] == "confirm_booking_details"
    assert data["conversation_reply"]["tts_audio"] == {
        "session_id": "session-voice-1",
        "audio_base64": "ZmFrZS1hdWRpbw==",
        "audio_path": None,
        "mime_type": "audio/mpeg",
        "language": "vi",
        "provider": "fake-tts",
        "latency_ms": 7,
        "audio_size_bytes": 10,
        "audio_duration_sec": None,
        "real_time_factor": None,
    }


def test_conversation_chat_endpoint_returns_booking_after_confirmation(monkeypatch, user_client) -> None:
    monkeypatch.setenv("TTS_ENABLED", "true")
    patch_fake_tts(monkeypatch)
    monkeypatch.setattr(
        conversation_routes,
        "create_booking_dialogue_service",
        lambda: FakeConfirmedBookingDialogueService(),
    )
    client = user_client

    response = client.post(
        "/conversation/chat",
        json={
            "session_id": "session-1",
            "message": "Xác nhận",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["confirmed"] is True
    assert data["reply_type"] == "booking_confirmed"
    assert data["context"]["confirmed"] is True
    assert data["context"]["booking"] == {
        "booking_id": "BK-12345678",
        "pickup": "VinUni",
        "destination": "Bệnh viện Bạch Mai",
        "vehicle_type": "xe 4 chỗ",
        "status": "confirmed",
    }


def test_conversation_voice_endpoint_returns_booking_after_confirmation(monkeypatch, user_client) -> None:
    monkeypatch.setenv("STT_ENABLED", "true")
    monkeypatch.setenv("TTS_ENABLED", "true")
    patch_fake_tts(monkeypatch)
    monkeypatch.setattr(
        conversation_routes,
        "create_speech_to_text_service",
        lambda: FakeSpeechToTextService(),
    )
    monkeypatch.setattr(
        conversation_routes,
        "create_booking_dialogue_service",
        lambda: FakeConfirmedBookingDialogueService(),
    )
    client = user_client

    response = client.post(
        "/conversation/voice",
        json={
            "session_id": "session-voice-1",
            "audio_base64": "ZHVtbXk=",
            "mime_type": "audio/webm",
            "language": "vi",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["conversation_reply"]["confirmed"] is True
    assert data["conversation_reply"]["context"]["booking"]["booking_id"] == "BK-12345678"
    assert data["conversation_reply"]["context"]["booking"]["status"] == "confirmed"


def test_conversation_chat_skips_tts_when_disabled(monkeypatch, user_client) -> None:
    monkeypatch.setenv("TTS_ENABLED", "false")
    monkeypatch.setattr(
        conversation_routes,
        "create_booking_dialogue_service",
        lambda: FakeBookingDialogueService(),
    )
    monkeypatch.setattr(
        conversation_routes,
        "create_text_to_speech_service",
        lambda: (_ for _ in ()).throw(AssertionError("TTS service must not be created")),
    )

    response = user_client.post(
        "/conversation/chat",
        json={
            "session_id": "session-1",
            "message": "Tôi muốn đặt xe",
        },
    )

    assert response.status_code == 200
    assert response.json()["assistant_message"]
    assert response.json()["tts_audio"] is None


def test_conversation_voice_returns_503_when_stt_disabled(monkeypatch, user_client) -> None:
    monkeypatch.setenv("STT_ENABLED", "false")

    response = user_client.post(
        "/conversation/voice",
        json={
            "session_id": "session-voice-1",
            "audio_base64": "ZHVtbXk=",
            "mime_type": "audio/webm",
            "language": "vi",
        },
    )

    assert response.status_code == 503
    assert "STT_ENABLED=false" in response.json()["detail"]

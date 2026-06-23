from typing import Any

from dialogue.location_reply_interpreter import LLMPendingLocationReplyInterpreter
from llm import LLMProvider
from schemas import LocationCandidate, PendingLocationResolution


class FakeLLMProvider(LLMProvider):
    def __init__(self, response: dict[str, Any]) -> None:
        self.response = response
        self.user_payload: dict[str, Any] = {}

    def generate_json(
        self,
        system_prompt: str,
        user_payload: dict[str, Any],
    ) -> dict[str, Any]:
        self.user_payload = user_payload
        return self.response


def candidate(name: str) -> LocationCandidate:
    return LocationCandidate(ref_id=f"ref-{name}", name=name, display=f"{name}, Hà Nội")


def pending_location() -> PendingLocationResolution:
    return PendingLocationResolution(
        field_name="pickup",
        original_text="Bạch Mai",
        candidates=[candidate("Phường Bạch Mai"), candidate("Phố Bạch Mai")],
    )


def test_pending_location_reply_interpreter_selects_first_candidate_from_plain_number() -> None:
    provider = FakeLLMProvider({"action": "select", "selected_number": 1, "refined_text": None})
    interpreter = LLMPendingLocationReplyInterpreter(provider)

    reply = interpreter.interpret("1", pending_location())

    assert reply.action == "select"
    assert reply.selected_index == 0
    assert provider.user_payload["user_message"] == "1"


def test_pending_location_reply_interpreter_selects_first_candidate_from_so_mot() -> None:
    provider = FakeLLMProvider({"action": "select", "selected_number": 1, "refined_text": None})
    interpreter = LLMPendingLocationReplyInterpreter(provider)

    reply = interpreter.interpret("số 1", pending_location())

    assert reply.action == "select"
    assert reply.selected_index == 0
    assert provider.user_payload["user_message"] == "số 1"


def test_pending_location_reply_interpreter_selects_second_candidate_from_chon_hai() -> None:
    provider = FakeLLMProvider({"action": "select", "selected_number": 2, "refined_text": None})
    interpreter = LLMPendingLocationReplyInterpreter(provider)

    reply = interpreter.interpret("chọn 2", pending_location())

    assert reply.action == "select"
    assert reply.selected_index == 1
    assert provider.user_payload["user_message"] == "chọn 2"


def test_pending_location_reply_interpreter_marks_out_of_range_number_unknown() -> None:
    provider = FakeLLMProvider({"action": "select", "selected_number": 3, "refined_text": None})
    interpreter = LLMPendingLocationReplyInterpreter(provider)

    reply = interpreter.interpret("3", pending_location())

    assert reply.action == "unknown"
    assert reply.selected_index is None
    assert provider.user_payload["user_message"] == "3"


def test_pending_location_reply_interpreter_uses_llm_for_self_corrected_number() -> None:
    provider = FakeLLMProvider({"action": "select", "selected_number": 2, "refined_text": None})
    interpreter = LLMPendingLocationReplyInterpreter(provider)

    reply = interpreter.interpret("chọn 1 à không số 2", pending_location())

    assert reply.action == "select"
    assert reply.selected_index == 1
    assert provider.user_payload["user_message"] == "chọn 1 à không số 2"


def test_llm_pending_location_reply_interpreter_maps_select_response() -> None:
    provider = FakeLLMProvider({"action": "select", "selected_index": 1, "refined_text": None})
    interpreter = LLMPendingLocationReplyInterpreter(provider)

    reply = interpreter.interpret(
        "chọn Phố Bạch Mai",
        PendingLocationResolution(
            field_name="pickup",
            original_text="Bạch Mai",
            candidates=[candidate("Bệnh viện Bạch Mai"), candidate("Phố Bạch Mai")],
        ),
    )

    assert reply.action == "select"
    assert reply.selected_index == 1
    assert provider.user_payload["field_name"] == "pickup"
    assert provider.user_payload["candidates"][1]["display_number"] == 2
    assert provider.user_payload["candidates"][1]["name"] == "Phố Bạch Mai"


def test_llm_pending_location_reply_interpreter_maps_selected_number_response() -> None:
    provider = FakeLLMProvider({"action": "select", "selected_number": 1, "refined_text": None})
    interpreter = LLMPendingLocationReplyInterpreter(provider)

    reply = interpreter.interpret(
        "cái đầu",
        PendingLocationResolution(
            field_name="pickup",
            original_text="Bạch Mai",
            candidates=[candidate("Bệnh viện Bạch Mai"), candidate("Phố Bạch Mai")],
        ),
    )

    assert reply.action == "select"
    assert reply.selected_index == 0


def test_llm_pending_location_reply_interpreter_maps_refine_response() -> None:
    provider = FakeLLMProvider(
        {
            "action": "refine",
            "selected_index": None,
            "refined_text": "Bệnh viện Bạch Mai",
        }
    )
    interpreter = LLMPendingLocationReplyInterpreter(provider)

    reply = interpreter.interpret(
        "Tôi muốn đón ở Bệnh viện Bạch Mai",
        PendingLocationResolution(
            field_name="pickup",
            original_text="Bạch Mai",
            candidates=[candidate("Phường Bạch Mai"), candidate("Kfc Bạch Mai")],
        ),
    )

    assert reply.action == "refine"
    assert reply.refined_text == "Bệnh viện Bạch Mai"

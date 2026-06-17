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
    assert provider.user_payload["candidates"][1]["name"] == "Phố Bạch Mai"


def test_llm_pending_location_reply_interpreter_maps_numeric_select_response() -> None:
    provider = FakeLLMProvider({"action": "select", "selected_index": 0, "refined_text": None})
    interpreter = LLMPendingLocationReplyInterpreter(provider)

    reply = interpreter.interpret(
        "số 1",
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

from typing import Any

from dialogue.change_field_interpreter import LLMChangeFieldSelectionInterpreter
from llm import LLMProvider


class FakeLLMProvider(LLMProvider):
    def __init__(self, response: dict[str, Any]) -> None:
        self.response = response
        self.system_prompt = ""
        self.user_payload: dict[str, Any] = {}

    def generate_json(
        self,
        system_prompt: str,
        user_payload: dict[str, Any],
    ) -> dict[str, Any]:
        self.system_prompt = system_prompt
        self.user_payload = user_payload
        return self.response


def test_change_field_interpreter_maps_short_vehicle_reply() -> None:
    provider = FakeLLMProvider(
        {"action": "select_field", "field_name": "vehicle_type"}
    )
    interpreter = LLMChangeFieldSelectionInterpreter(provider)

    reply = interpreter.interpret("xe")

    assert reply.action == "select_field"
    assert reply.field_name == "vehicle_type"
    assert provider.user_payload == {"user_message": "xe"}
    assert "vehicle_type" in provider.system_prompt


def test_change_field_interpreter_maps_new_destination_value() -> None:
    provider = FakeLLMProvider({"action": "new_value", "field_name": "destination"})
    interpreter = LLMChangeFieldSelectionInterpreter(provider)

    reply = interpreter.interpret("đổi điểm đến sang Bệnh viện Bạch Mai")

    assert reply.action == "new_value"
    assert reply.field_name == "destination"


def test_change_field_interpreter_maps_invalid_response_to_unknown() -> None:
    provider = FakeLLMProvider({"action": "select_field", "field_name": "time"})
    interpreter = LLMChangeFieldSelectionInterpreter(provider)

    reply = interpreter.interpret("thời gian")

    assert reply.action == "unknown"
    assert reply.field_name is None

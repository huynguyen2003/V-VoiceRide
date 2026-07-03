from types import SimpleNamespace

from core import drain_metrics, reset_metrics
from llm.openai_json_provider import OpenAILLMProvider


def test_openai_provider_records_usage_tokens(monkeypatch) -> None:
    class FakeCompletions:
        def create(self, **kwargs):
            assert kwargs["model"] == "gpt-test"
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(message=SimpleNamespace(content='{"result": {"ok": true}}'))
                ],
                usage=SimpleNamespace(
                    prompt_tokens=120,
                    completion_tokens=30,
                    total_tokens=150,
                    prompt_tokens_details=SimpleNamespace(cached_tokens=20),
                    completion_tokens_details=SimpleNamespace(reasoning_tokens=5),
                ),
            )

    fake_client = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions()))
    monkeypatch.setattr(
        "llm.openai_json_provider._create_openai_client",
        lambda api_key: fake_client,
    )
    monkeypatch.setenv("EVAL_COLLECT_TELEMETRY", "true")
    monkeypatch.setenv("OPENAI_INPUT_USD_PER_1M_TOKENS", "0.15")
    monkeypatch.setenv("OPENAI_OUTPUT_USD_PER_1M_TOKENS", "0.60")
    reset_metrics()

    result = OpenAILLMProvider(api_key="test-key", model="gpt-test").generate_json(
        "system",
        {"message": "hello"},
    )

    assert result == {"result": {"ok": True}}
    event = drain_metrics()[0]
    assert event["event"] == "openai_llm_completed"
    assert event["prompt_tokens"] == 120
    assert event["completion_tokens"] == 30
    assert event["total_tokens"] == 150
    assert event["cached_tokens"] == 20
    assert event["reasoning_tokens"] == 5
    assert event["token_usage_missing"] is False
    assert event["estimated_cost_usd"] == 0.000036

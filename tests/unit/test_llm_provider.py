import pytest

from llm import create_llm_provider


def test_create_llm_provider_rejects_unknown_provider(monkeypatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "unknown")

    with pytest.raises(ValueError, match="LLM_PROVIDER"):
        create_llm_provider()

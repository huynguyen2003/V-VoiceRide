import os

from .base import LLMProvider
from .openai_json_provider import OpenAILLMProvider


def create_llm_provider() -> LLMProvider:
    provider = os.getenv("LLM_PROVIDER", "openai").lower()
    if provider == "openai":
        return OpenAILLMProvider()

    raise ValueError(f"LLM_PROVIDER không được hỗ trợ: {provider}")

from __future__ import annotations

import json
import os
from typing import Any

from .base import LLMProvider


class OpenAILLMProvider(LLMProvider):
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
    ) -> None:
        self._api_key = api_key or os.getenv("OPENAI_API_KEY")
        self._model = model or os.getenv("OPENAI_DIALOGUE_MODEL", "gpt-4o-mini")

    def generate_json(
        self,
        system_prompt: str,
        user_payload: dict[str, Any],
    ) -> dict[str, Any]:
        if not self._api_key:
            raise ValueError("OPENAI_API_KEY chưa được cấu hình.")

        client = _create_openai_client(self._api_key)
        response = client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
            ],
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content or "{}"
        data = json.loads(content)
        if not isinstance(data, dict):
            raise ValueError("LLM phải trả về JSON object.")

        return data


def _create_openai_client(api_key: str) -> Any:
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("Thiếu package openai. Hãy cài dependencies trước.") from exc

    return OpenAI(api_key=api_key)

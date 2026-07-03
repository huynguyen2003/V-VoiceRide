from __future__ import annotations

import json
import logging
import os
from time import perf_counter
from typing import Any

from core import log_event, record_metric

from .base import LLMProvider


logger = logging.getLogger(__name__)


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
        response_schema: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not self._api_key:
            raise ValueError("OPENAI_API_KEY chưa được cấu hình.")

        client = _create_openai_client(self._api_key)
        response_format: dict[str, Any] = {"type": "json_object"}
        if response_schema:
            response_format = {
                "type": "json_schema",
                "json_schema": {
                    "name": "dialogue_action",
                    "strict": False,
                    "schema": response_schema,
                },
            }

        started_at = perf_counter()
        try:
            response = client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
                ],
                response_format=response_format,
            )
        except Exception as exc:
            fields = {
                "module": "openai",
                "openai_model": self._model,
                "openai_latency_ms": _elapsed_ms(started_at),
                "openai_error_type": exc.__class__.__name__,
            }
            record_metric("openai_llm_failed", **fields)
            log_event(
                logger,
                "openai_llm_failed",
                "OpenAI dialogue request failed",
                level=logging.ERROR,
                **fields,
            )
            raise

        request_latency_ms = _elapsed_ms(started_at)
        content = response.choices[0].message.content or "{}"
        parse_started_at = perf_counter()
        try:
            data = json.loads(content)
        except Exception as exc:
            fields = {
                "module": "openai",
                "openai_model": self._model,
                "openai_latency_ms": request_latency_ms,
                "json_parse_success": False,
                "json_parse_latency_ms": _elapsed_ms(parse_started_at),
                "openai_error_type": exc.__class__.__name__,
                **_usage_fields(getattr(response, "usage", None)),
            }
            record_metric("openai_llm_failed", **fields)
            log_event(
                logger,
                "openai_llm_failed",
                "OpenAI dialogue response JSON parse failed",
                level=logging.ERROR,
                **fields,
            )
            raise

        if not isinstance(data, dict):
            fields = {
                "module": "openai",
                "openai_model": self._model,
                "openai_latency_ms": request_latency_ms,
                "json_parse_success": False,
                "json_parse_latency_ms": _elapsed_ms(parse_started_at),
                "openai_error_type": "InvalidJSONRoot",
                **_usage_fields(getattr(response, "usage", None)),
            }
            record_metric("openai_llm_failed", **fields)
            log_event(
                logger,
                "openai_llm_failed",
                "OpenAI dialogue response was not a JSON object",
                level=logging.ERROR,
                **fields,
            )
            raise ValueError("LLM phải trả về JSON object.")

        fields = {
            "module": "openai",
            "openai_model": self._model,
            "openai_latency_ms": request_latency_ms,
            "json_parse_success": True,
            "json_parse_latency_ms": _elapsed_ms(parse_started_at),
            **_usage_fields(getattr(response, "usage", None)),
        }
        record_metric("openai_llm_completed", **fields)
        log_event(
            logger,
            "openai_llm_completed",
            "OpenAI dialogue request completed",
            **fields,
        )

        return data


def _create_openai_client(api_key: str) -> Any:
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("Thiếu package openai. Hãy cài dependencies trước.") from exc

    return OpenAI(api_key=api_key)


def _usage_fields(usage: Any) -> dict[str, Any]:
    prompt_tokens = _get_attr(usage, "prompt_tokens")
    completion_tokens = _get_attr(usage, "completion_tokens")
    total_tokens = _get_attr(usage, "total_tokens")
    prompt_details = _get_attr(usage, "prompt_tokens_details")
    completion_details = _get_attr(usage, "completion_tokens_details")
    cached_tokens = _get_attr(prompt_details, "cached_tokens")
    reasoning_tokens = _get_attr(completion_details, "reasoning_tokens")
    fields = {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "cached_tokens": cached_tokens,
        "reasoning_tokens": reasoning_tokens,
        "token_usage_missing": total_tokens is None,
    }
    fields["estimated_cost_usd"] = _estimated_cost_usd(prompt_tokens, completion_tokens)
    return fields


def _estimated_cost_usd(prompt_tokens: Any, completion_tokens: Any) -> float | None:
    if not isinstance(prompt_tokens, int) or not isinstance(completion_tokens, int):
        return None
    input_rate = _env_float("OPENAI_INPUT_USD_PER_1M_TOKENS")
    output_rate = _env_float("OPENAI_OUTPUT_USD_PER_1M_TOKENS")
    if input_rate is None or output_rate is None:
        return None
    return round((prompt_tokens * input_rate + completion_tokens * output_rate) / 1_000_000, 8)


def _env_float(name: str) -> float | None:
    value = os.getenv(name)
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _get_attr(obj: Any, name: str) -> Any:
    if obj is None:
        return None
    if isinstance(obj, dict):
        return obj.get(name)
    return getattr(obj, name, None)


def _elapsed_ms(started_at: float) -> int:
    return round((perf_counter() - started_at) * 1000)

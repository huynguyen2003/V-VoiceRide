from abc import ABC, abstractmethod
from typing import Any


class LLMProvider(ABC):
    """Interface chung cho provider LLM trả dữ liệu JSON có cấu trúc."""

    @abstractmethod
    def generate_json(
        self,
        system_prompt: str,
        user_payload: dict[str, Any],
        response_schema: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Gọi LLM với prompt và payload, sau đó trả về JSON object."""

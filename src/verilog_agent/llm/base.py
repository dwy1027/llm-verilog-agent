from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


class LLMError(RuntimeError):
    """Raised when a backend cannot produce a completion."""


@dataclass
class CompletionStats:
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    latency_s: float = 0.0
    estimated: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "latency_s": self.latency_s,
            "estimated": self.estimated,
        }


class LLMBackend(Protocol):
    name: str

    def complete(
        self,
        messages: list[dict[str, str]],
        *,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        ...

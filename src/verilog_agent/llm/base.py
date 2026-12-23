from __future__ import annotations

from typing import Any, Protocol


class LLMError(RuntimeError):
    """Raised when a backend cannot produce a completion."""


class LLMBackend(Protocol):
    name: str

    def complete(
        self,
        messages: list[dict[str, str]],
        *,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        ...

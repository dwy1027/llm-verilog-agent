from __future__ import annotations

from verilog_agent.config import LLMConfig
from verilog_agent.llm.base import LLMBackend, LLMError
from verilog_agent.llm.mock import MockBackend
from verilog_agent.llm.openai_compat import OpenAICompatBackend


def make_backend(config: LLMConfig) -> LLMBackend:
    if config.backend == "mock":
        return MockBackend(mode=config.mock_mode)
    if config.backend in {"openai", "ollama", "llamacpp"}:
        return OpenAICompatBackend(config)
    raise LLMError(
        f"Unknown backend '{config.backend}'. Use mock, openai, ollama, or llamacpp."
    )

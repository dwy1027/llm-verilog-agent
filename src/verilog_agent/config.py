"""Runtime configuration loaded from environment variables and CLI flags."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env(*names: str, default: str = "") -> str:
    for name in names:
        value = os.environ.get(name)
        if value:
            return value
    return default


@dataclass
class LLMConfig:
    backend: str
    model: str
    base_url: str
    api_key: str
    temperature: float = 0.0
    max_tokens: int = 1536
    timeout_s: float = 120.0
    mock_mode: str = "repair"


def default_model_for(backend: str) -> str:
    if backend == "openai":
        return _env("LLM_MODEL", "OPENAI_MODEL", default="gpt-4o-mini")
    if backend == "ollama":
        return _env("LLM_MODEL", "OLLAMA_MODEL", default="qwen2.5-coder:1.5b")
    if backend == "llamacpp":
        return _env("LLM_MODEL", default="local-model")
    if backend == "mock":
        return "mock"
    return _env("LLM_MODEL", default="gpt-4o-mini")


def default_base_url_for(backend: str) -> str:
    if backend == "openai":
        return _env("LLM_BASE_URL", "OPENAI_BASE_URL", default="https://api.openai.com/v1")
    if backend == "ollama":
        return _env("LLM_BASE_URL", "OLLAMA_BASE_URL", default="http://127.0.0.1:11434/v1")
    if backend == "llamacpp":
        return _env("LLM_BASE_URL", "LLAMACPP_BASE_URL", default="http://127.0.0.1:8080/v1")
    return _env("LLM_BASE_URL", default="")


def default_api_key_for(backend: str) -> str:
    if backend == "openai":
        return _env("LLM_API_KEY", "OPENAI_API_KEY")
    if backend in {"ollama", "llamacpp"}:
        return _env("LLM_API_KEY", default="local")
    return ""


def load_llm_config(
    backend: str,
    *,
    model: str | None = None,
    base_url: str | None = None,
    api_key: str | None = None,
    temperature: float = 0.0,
    max_tokens: int = 1536,
    timeout_s: float = 120.0,
    mock_mode: str = "repair",
) -> LLMConfig:
    return LLMConfig(
        backend=backend,
        model=model or default_model_for(backend),
        base_url=(base_url or default_base_url_for(backend)).rstrip("/"),
        api_key=api_key if api_key is not None else default_api_key_for(backend),
        temperature=temperature,
        max_tokens=max_tokens,
        timeout_s=timeout_s,
        mock_mode=mock_mode,
    )

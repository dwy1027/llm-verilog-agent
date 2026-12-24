"""OpenAI-compatible chat completions client using only the standard library."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any

from verilog_agent.config import LLMConfig
from verilog_agent.llm.base import CompletionStats, LLMError


class OpenAICompatBackend:
    def __init__(self, config: LLMConfig, name: str | None = None) -> None:
        self.config = config
        self.name = name or config.backend
        self.last_stats = CompletionStats()

    def complete(
        self,
        messages: list[dict[str, str]],
        *,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        del metadata
        if self.config.backend == "openai" and not self.config.api_key:
            raise LLMError(
                "No API key found. Set LLM_API_KEY or OPENAI_API_KEY for the openai backend."
            )

        url = f"{self.config.base_url}/chat/completions"
        payload = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key or 'local'}",
        }
        request = urllib.request.Request(url, data=body, headers=headers, method="POST")
        started = time.perf_counter()
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout_s) as response:
                raw = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise LLMError(f"HTTP {exc.code} from {url}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise LLMError(f"Could not reach {url}: {exc.reason}") from exc
        latency = time.perf_counter() - started

        try:
            data = json.loads(raw)
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise LLMError(f"Unexpected completion payload from {url}: {raw[:500]}") from exc

        if not isinstance(content, str) or not content.strip():
            raise LLMError("Model returned an empty completion.")

        usage = data.get("usage") if isinstance(data, dict) else None
        prompt_tokens = None
        completion_tokens = None
        estimated = False
        if isinstance(usage, dict):
            prompt_tokens = _as_int(usage.get("prompt_tokens"))
            completion_tokens = _as_int(usage.get("completion_tokens"))
        if prompt_tokens is None:
            prompt_tokens = _estimate_tokens(messages)
            estimated = True
        if completion_tokens is None:
            completion_tokens = max(1, len(content) // 4)
            estimated = True
        self.last_stats = CompletionStats(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            latency_s=latency,
            estimated=estimated,
        )
        return content


def _as_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _estimate_tokens(messages: list[dict[str, str]]) -> int:
    chars = sum(len(m.get("content", "")) for m in messages)
    return max(1, chars // 4)

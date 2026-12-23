"""OpenAI-compatible chat completions client using only the standard library."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from verilog_agent.config import LLMConfig
from verilog_agent.llm.base import LLMError


class OpenAICompatBackend:
    def __init__(self, config: LLMConfig, name: str | None = None) -> None:
        self.config = config
        self.name = name or config.backend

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
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout_s) as response:
                raw = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise LLMError(f"HTTP {exc.code} from {url}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise LLMError(f"Could not reach {url}: {exc.reason}") from exc

        try:
            data = json.loads(raw)
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise LLMError(f"Unexpected completion payload from {url}: {raw[:500]}") from exc

        if not isinstance(content, str) or not content.strip():
            raise LLMError("Model returned an empty completion.")
        return content

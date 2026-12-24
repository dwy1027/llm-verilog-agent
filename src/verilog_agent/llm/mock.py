"""Deterministic mock backend for unit tests, CI, and pipeline plumbing checks.

This stub is not a language model. In repair mode the first round returns a
buggy module and later rounds return the reference module. That exercises
compile, simulate, feedback, and reporting. It is not evidence of repair skill.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import time

from verilog_agent.bench.problems import builtin_root
from verilog_agent.llm.base import CompletionStats, LLMError

FAIL_MODULE = """module TopModule (
  output dummy
);
  assign dummy = 1'b0;
endmodule
"""


class MockBackend:
    name = "mock"

    def __init__(self, mode: str = "repair") -> None:
        if mode not in {"repair", "oracle", "fail"}:
            raise LLMError(f"Unknown mock mode: {mode}")
        self.mode = mode
        self.last_stats = CompletionStats()

    def complete(
        self,
        messages: list[dict[str, str]],
        *,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        started = time.perf_counter()
        metadata = metadata or {}
        text = self._respond(messages, metadata)
        self.last_stats = CompletionStats(
            prompt_tokens=max(1, sum(len(m.get("content", "")) for m in messages) // 4),
            completion_tokens=max(1, len(text) // 4),
            latency_s=time.perf_counter() - started,
            estimated=True,
        )
        return text

    def _respond(
        self,
        messages: list[dict[str, str]],
        metadata: dict[str, Any],
    ) -> str:
        del messages
        problem_id = metadata.get("problem_id")
        round_idx = int(metadata.get("round", 0))
        module_name = metadata.get("module_name", "TopModule")

        if self.mode == "fail" or not problem_id:
            return _fence(_rename(FAIL_MODULE, module_name))

        problem_dir = builtin_root() / str(problem_id)
        ref_path = problem_dir / "ref.v"
        buggy_path = problem_dir / "buggy.v"

        if self.mode == "oracle":
            if not ref_path.is_file():
                return _fence(_rename(FAIL_MODULE, module_name))
            return _fence(ref_path.read_text(encoding="utf-8"))

        # repair mode: first attempt is the buggy design when available
        if round_idx == 0 and buggy_path.is_file():
            return _fence(buggy_path.read_text(encoding="utf-8"))
        if ref_path.is_file():
            return _fence(ref_path.read_text(encoding="utf-8"))
        return _fence(_rename(FAIL_MODULE, module_name))


def _fence(hdl: str) -> str:
    return f"```verilog\n{hdl.strip()}\n```\n"


def _rename(hdl: str, module_name: str) -> str:
    return hdl.replace("module TopModule", f"module {module_name}", 1)

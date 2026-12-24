"""Generate a Verilog module and repair it with compiler/simulator feedback."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from verilog_agent.eda.runner import CheckResult, check_design
from verilog_agent.eda.sandbox import SandboxLimits
from verilog_agent.extract import extract_verilog
from verilog_agent.llm.base import CompletionStats, LLMBackend, LLMError
from verilog_agent.prompts import (
    SYSTEM_PROMPT,
    generation_user_prompt,
    repair_user_prompt,
    unified_hdl_diff,
)


@dataclass
class Attempt:
    round: int
    raw_response: str
    hdl: str | None
    check: CheckResult | None
    error: str | None = None
    stats: CompletionStats | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "round": self.round,
            "raw_response": self.raw_response,
            "hdl": self.hdl,
            "check": None if self.check is None else self.check.to_dict(),
            "error": self.error,
            "stats": None if self.stats is None else self.stats.to_dict(),
        }


@dataclass
class PipelineResult:
    problem_id: str
    passed: bool
    repairs_used: int
    max_repairs: int
    attempts: list[Attempt] = field(default_factory=list)
    final_hdl: str | None = None
    passed_first: bool = False
    synth_ok: bool | None = None
    cell_count: int | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_s: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "problem_id": self.problem_id,
            "passed": self.passed,
            "passed_first": self.passed_first,
            "repairs_used": self.repairs_used,
            "max_repairs": self.max_repairs,
            "synth_ok": self.synth_ok,
            "cell_count": self.cell_count,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "latency_s": self.latency_s,
            "final_hdl": self.final_hdl,
            "attempts": [a.to_dict() for a in self.attempts],
        }


def run_pipeline(
    *,
    backend: LLMBackend,
    spec: str,
    testbench: Path,
    work_dir: Path,
    problem_id: str,
    module_name: str = "TopModule",
    extra_sources: list[Path] | None = None,
    max_repairs: int = 0,
    lint: bool = True,
    synth: bool = True,
    include_diff: bool = True,
    sandbox: SandboxLimits | None = None,
) -> PipelineResult:
    work_dir.mkdir(parents=True, exist_ok=True)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": generation_user_prompt(spec, module_name)},
    ]
    attempts: list[Attempt] = []
    last_hdl: str | None = None
    prev_hdl: str | None = None
    passed = False
    repairs_used = 0
    passed_first = False

    for round_idx in range(max_repairs + 1):
        metadata = {
            "problem_id": problem_id,
            "round": round_idx,
            "module_name": module_name,
        }
        try:
            raw = backend.complete(messages, metadata=metadata)
        except LLMError as exc:
            raw = ""
            stats = getattr(backend, "last_stats", None)
            attempt_dir = work_dir / f"round_{round_idx}"
            attempt_dir.mkdir(parents=True, exist_ok=True)
            attempts.append(
                Attempt(
                    round=round_idx,
                    raw_response=raw,
                    hdl=None,
                    check=None,
                    error=str(exc),
                    stats=stats if isinstance(stats, CompletionStats) else None,
                )
            )
            _write_json(attempt_dir / "attempt.json", attempts[-1].to_dict())
            passed = False
            repairs_used = round_idx
            break
        stats = getattr(backend, "last_stats", None)
        hdl = extract_verilog(raw, expected_module=module_name)
        attempt_dir = work_dir / f"round_{round_idx}"
        attempt_dir.mkdir(parents=True, exist_ok=True)
        if hdl is None:
            check = None
            error = "Could not extract a Verilog module from the model response."
            passed = False
        else:
            last_hdl = hdl
            (attempt_dir / "dut.v").write_text(hdl, encoding="utf-8")
            check = check_design(
                dut_source=hdl,
                testbench=testbench,
                work_dir=attempt_dir,
                extra_sources=extra_sources,
                top_module=module_name,
                lint=lint,
                synth=synth,
                sandbox=sandbox,
            )
            error = None
            passed = check.passed

        if round_idx == 0:
            passed_first = passed

        attempts.append(
            Attempt(
                round=round_idx,
                raw_response=raw,
                hdl=hdl,
                check=check,
                error=error,
                stats=stats if isinstance(stats, CompletionStats) else None,
            )
        )
        _write_json(attempt_dir / "attempt.json", attempts[-1].to_dict())

        if passed:
            repairs_used = round_idx
            break

        if round_idx >= max_repairs:
            repairs_used = round_idx
            break

        feedback_parts = []
        if error:
            feedback_parts.append(error)
        if check is not None:
            feedback_parts.append(check.feedback or check.stderr or check.stdout)
        feedback = "\n\n".join(p for p in feedback_parts if p)
        diff_text = None
        if include_diff and prev_hdl and hdl:
            diff_text = unified_hdl_diff(prev_hdl, hdl) or None
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": generation_user_prompt(spec, module_name)},
            {"role": "assistant", "content": raw},
            {
                "role": "user",
                "content": repair_user_prompt(
                    spec,
                    module_name,
                    hdl or raw,
                    feedback,
                    previous_diff=diff_text,
                ),
            },
        ]
        prev_hdl = hdl or prev_hdl

    last = attempts[-1] if attempts else None
    last_check = last.check if last else None
    prompt_tokens = 0
    completion_tokens = 0
    latency_s = 0.0
    for attempt in attempts:
        if attempt.stats is None:
            continue
        prompt_tokens += attempt.stats.prompt_tokens or 0
        completion_tokens += attempt.stats.completion_tokens or 0
        latency_s += attempt.stats.latency_s

    result = PipelineResult(
        problem_id=problem_id,
        passed=passed,
        repairs_used=repairs_used,
        max_repairs=max_repairs,
        attempts=attempts,
        final_hdl=last_hdl,
        passed_first=passed_first,
        synth_ok=None if last_check is None else last_check.synth_ok,
        cell_count=None if last_check is None else last_check.cell_count,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        latency_s=latency_s,
    )
    _write_json(work_dir / "result.json", result.to_dict())
    if last_hdl:
        (work_dir / "final.v").write_text(last_hdl, encoding="utf-8")
    return result


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

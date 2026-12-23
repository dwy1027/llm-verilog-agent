"""Generate a Verilog module and repair it with compiler/simulator feedback."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from verilog_agent.eda.runner import CheckResult, check_design
from verilog_agent.extract import extract_verilog
from verilog_agent.llm.base import LLMBackend
from verilog_agent.prompts import SYSTEM_PROMPT, generation_user_prompt, repair_user_prompt


@dataclass
class Attempt:
    round: int
    raw_response: str
    hdl: str | None
    check: CheckResult | None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "round": self.round,
            "raw_response": self.raw_response,
            "hdl": self.hdl,
            "check": None if self.check is None else self.check.to_dict(),
            "error": self.error,
        }


@dataclass
class PipelineResult:
    problem_id: str
    passed: bool
    repairs_used: int
    max_repairs: int
    attempts: list[Attempt] = field(default_factory=list)
    final_hdl: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "problem_id": self.problem_id,
            "passed": self.passed,
            "repairs_used": self.repairs_used,
            "max_repairs": self.max_repairs,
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
) -> PipelineResult:
    work_dir.mkdir(parents=True, exist_ok=True)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": generation_user_prompt(spec, module_name)},
    ]
    attempts: list[Attempt] = []
    last_hdl: str | None = None
    passed = False
    repairs_used = 0

    for round_idx in range(max_repairs + 1):
        metadata = {
            "problem_id": problem_id,
            "round": round_idx,
            "module_name": module_name,
        }
        raw = backend.complete(messages, metadata=metadata)
        hdl = extract_verilog(raw, expected_module=module_name)
        attempt_dir = work_dir / f"round_{round_idx}"
        if hdl is None:
            check = None
            error = "Could not extract a Verilog module from the model response."
            passed = False
        else:
            last_hdl = hdl
            (attempt_dir).mkdir(parents=True, exist_ok=True)
            (attempt_dir / "dut.v").write_text(hdl, encoding="utf-8")
            check = check_design(
                dut_source=hdl,
                testbench=testbench,
                work_dir=attempt_dir,
                extra_sources=extra_sources,
                top_module=module_name,
                lint=lint,
            )
            error = None
            passed = check.passed

        attempts.append(Attempt(round=round_idx, raw_response=raw, hdl=hdl, check=check, error=error))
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
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": generation_user_prompt(spec, module_name)},
            {"role": "assistant", "content": raw},
            {
                "role": "user",
                "content": repair_user_prompt(spec, module_name, hdl or raw, feedback),
            },
        ]

    result = PipelineResult(
        problem_id=problem_id,
        passed=passed,
        repairs_used=repairs_used,
        max_repairs=max_repairs,
        attempts=attempts,
        final_hdl=last_hdl,
    )
    _write_json(work_dir / "result.json", result.to_dict())
    if last_hdl:
        (work_dir / "final.v").write_text(last_hdl, encoding="utf-8")
    return result


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

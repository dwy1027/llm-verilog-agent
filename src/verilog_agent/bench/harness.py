from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from verilog_agent.bench.problems import Problem
from verilog_agent.bench.report import mean, pass_at_1, repair_success_rate, write_csv, write_jsonl
from verilog_agent.eda.sandbox import SandboxLimits
from verilog_agent.llm.base import LLMBackend
from verilog_agent.pipeline import PipelineResult, run_pipeline

PER_PROBLEM_FIELDS = [
    "dataset",
    "problem_id",
    "max_repairs",
    "passed",
    "passed_first",
    "repairs_used",
    "attempts",
    "stage",
    "lint_ok",
    "mismatches",
    "samples",
    "synth_ok",
    "cell_count",
    "prompt_tokens",
    "completion_tokens",
    "latency_s",
]

SUMMARY_FIELDS = [
    "dataset",
    "backend",
    "model",
    "max_repairs",
    "n_problems",
    "n_passed",
    "pass_at_1",
    "n_synth",
    "synth_pass_rate",
    "repair_success_rate",
    "avg_prompt_tokens",
    "avg_completion_tokens",
    "avg_latency_s",
]


def evaluate(
    *,
    backend: LLMBackend,
    problems: list[Problem],
    out_dir: Path,
    repair_budgets: list[int],
    lint: bool = True,
    synth: bool = True,
    include_diff: bool = True,
    resume: bool = False,
    workers: int = 1,
    sandbox: SandboxLimits | None = None,
    model_name: str | None = None,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    summaries: list[dict[str, Any]] = []
    per_problem_rows: list[dict[str, Any]] = []
    locked_backend = _LockedBackend(backend)

    for budget in repair_budgets:
        rows_for_budget: list[dict[str, Any]] = []

        def _run_one(problem: Problem, budget: int = budget) -> dict[str, Any]:
            work = out_dir / f"repairs_{budget}" / problem.problem_id
            result_path = work / "result.json"
            if resume and result_path.is_file():
                payload = json.loads(result_path.read_text(encoding="utf-8"))
                result = _result_from_saved(payload)
            else:
                result = run_pipeline(
                    backend=locked_backend,
                    spec=problem.spec,
                    testbench=problem.testbench,
                    work_dir=work,
                    problem_id=problem.problem_id,
                    module_name=problem.module_name,
                    extra_sources=list(problem.extra_sources),
                    max_repairs=budget,
                    lint=lint,
                    synth=synth,
                    include_diff=include_diff,
                    sandbox=sandbox,
                )
            last = result.attempts[-1] if result.attempts else None
            check = last.check if last else None
            row = {
                "dataset": problem.dataset,
                "problem_id": problem.problem_id,
                "max_repairs": budget,
                "passed": result.passed,
                "passed_first": result.passed_first,
                "repairs_used": result.repairs_used,
                "attempts": len(result.attempts),
                "stage": None if check is None else check.stage,
                "lint_ok": None if check is None else check.lint_ok,
                "mismatches": None if check is None else check.mismatches,
                "samples": None if check is None else check.samples,
                "synth_ok": result.synth_ok,
                "cell_count": result.cell_count,
                "prompt_tokens": result.prompt_tokens,
                "completion_tokens": result.completion_tokens,
                "latency_s": round(result.latency_s, 4),
            }
            print(
                f"[{problem.dataset}] repairs={budget} {problem.problem_id}: "
                f"{'PASS' if result.passed else 'FAIL'}"
                f" synth={result.synth_ok}"
            )
            return row

        if workers <= 1:
            for problem in problems:
                rows_for_budget.append(_run_one(problem))
        else:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futures = {pool.submit(_run_one, problem): problem for problem in problems}
                by_id: dict[str, dict[str, Any]] = {}
                for future in as_completed(futures):
                    row = future.result()
                    by_id[row["problem_id"]] = row
            rows_for_budget = [by_id[p.problem_id] for p in problems if p.problem_id in by_id]

        per_problem_rows.extend(rows_for_budget)
        flags = [bool(row["passed"]) for row in rows_for_budget]
        synth_flags = [row["synth_ok"] for row in rows_for_budget if row["synth_ok"] is not None]
        summary = {
            "dataset": problems[0].dataset if problems else "",
            "backend": backend.name,
            "model": model_name or backend.name,
            "max_repairs": budget,
            "n_problems": len(problems),
            "n_passed": sum(1 for flag in flags if flag),
            "pass_at_1": pass_at_1(flags),
            "n_synth": sum(1 for flag in synth_flags if flag),
            "synth_pass_rate": pass_at_1([bool(flag) for flag in synth_flags]) if synth_flags else None,
            "repair_success_rate": repair_success_rate(rows_for_budget) if budget > 0 else None,
            "avg_prompt_tokens": mean([float(row["prompt_tokens"]) for row in rows_for_budget]),
            "avg_completion_tokens": mean([float(row["completion_tokens"]) for row in rows_for_budget]),
            "avg_latency_s": mean([float(row["latency_s"]) for row in rows_for_budget]),
        }
        summaries.append(summary)
        print(
            f"pass@1 repairs={budget}: {summary['n_passed']}/{summary['n_problems']} "
            f"= {summary['pass_at_1']:.4f}"
        )

    write_jsonl(out_dir / "per_problem.jsonl", per_problem_rows)
    write_csv(out_dir / "per_problem.csv", per_problem_rows, PER_PROBLEM_FIELDS)
    write_csv(out_dir / "summary.csv", summaries, SUMMARY_FIELDS)
    payload = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "summaries": summaries,
        "problems": [p.problem_id for p in problems],
        "include_diff": include_diff,
        "synth": synth,
        "note": (
            "mock backend scores measure pipeline plumbing only"
            if backend.name == "mock"
            else None
        ),
    }
    (out_dir / "summary.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


class _LockedBackend:
    """Serialize completion calls and snapshot token stats for worker threads."""

    def __init__(self, inner: LLMBackend) -> None:
        self.inner = inner
        self.name = inner.name
        self._lock = threading.Lock()
        self._local = threading.local()

    @property
    def last_stats(self):
        return getattr(self._local, "stats", None)

    def complete(self, messages, *, metadata=None):
        with self._lock:
            text = self.inner.complete(messages, metadata=metadata)
            self._local.stats = getattr(self.inner, "last_stats", None)
            return text


def _result_from_saved(payload: dict[str, Any]) -> PipelineResult:
    from verilog_agent.eda.runner import CheckResult
    from verilog_agent.eda.synth import SynthResult
    from verilog_agent.llm.base import CompletionStats
    from verilog_agent.pipeline import Attempt

    attempts: list[Attempt] = []
    for item in payload.get("attempts") or []:
        check_payload = item.get("check")
        check = None
        if isinstance(check_payload, dict):
            synth_payload = check_payload.get("synth")
            synth_obj = None
            if isinstance(synth_payload, dict):
                synth_obj = SynthResult(
                    available=bool(synth_payload.get("available")),
                    synthesizable=synth_payload.get("synthesizable"),
                    cell_count=synth_payload.get("cell_count"),
                    flags=list(synth_payload.get("flags") or []),
                    stdout=synth_payload.get("stdout") or "",
                    stderr=synth_payload.get("stderr") or "",
                    command=synth_payload.get("command") or "",
                    skipped_reason=synth_payload.get("skipped_reason"),
                )
            check = CheckResult(
                passed=bool(check_payload.get("passed")),
                stage=str(check_payload.get("stage") or ""),
                lint_ok=check_payload.get("lint_ok"),
                compile_ok=bool(check_payload.get("compile_ok")),
                sim_ok=bool(check_payload.get("sim_ok")),
                mismatches=check_payload.get("mismatches"),
                samples=check_payload.get("samples"),
                stdout=check_payload.get("stdout") or "",
                stderr=check_payload.get("stderr") or "",
                feedback=check_payload.get("feedback") or "",
                commands=list(check_payload.get("commands") or []),
                synth=synth_obj,
            )
        stats_payload = item.get("stats")
        stats = None
        if isinstance(stats_payload, dict):
            stats = CompletionStats(
                prompt_tokens=stats_payload.get("prompt_tokens"),
                completion_tokens=stats_payload.get("completion_tokens"),
                latency_s=float(stats_payload.get("latency_s") or 0.0),
                estimated=bool(stats_payload.get("estimated")),
            )
        attempts.append(
            Attempt(
                round=int(item.get("round") or 0),
                raw_response=item.get("raw_response") or "",
                hdl=item.get("hdl"),
                check=check,
                error=item.get("error"),
                stats=stats,
            )
        )
    return PipelineResult(
        problem_id=str(payload.get("problem_id") or ""),
        passed=bool(payload.get("passed")),
        repairs_used=int(payload.get("repairs_used") or 0),
        max_repairs=int(payload.get("max_repairs") or 0),
        attempts=attempts,
        final_hdl=payload.get("final_hdl"),
        passed_first=bool(payload.get("passed_first")),
        synth_ok=payload.get("synth_ok"),
        cell_count=payload.get("cell_count"),
        prompt_tokens=int(payload.get("prompt_tokens") or 0),
        completion_tokens=int(payload.get("completion_tokens") or 0),
        latency_s=float(payload.get("latency_s") or 0.0),
    )

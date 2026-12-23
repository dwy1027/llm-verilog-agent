from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from verilog_agent.bench.problems import Problem
from verilog_agent.bench.report import pass_at_1, write_csv, write_jsonl
from verilog_agent.llm.base import LLMBackend
from verilog_agent.pipeline import run_pipeline


def evaluate(
    *,
    backend: LLMBackend,
    problems: list[Problem],
    out_dir: Path,
    repair_budgets: list[int],
    lint: bool = True,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    summaries: list[dict[str, Any]] = []
    per_problem_rows: list[dict[str, Any]] = []

    for budget in repair_budgets:
        flags: list[bool] = []
        for problem in problems:
            work = out_dir / f"repairs_{budget}" / problem.problem_id
            result = run_pipeline(
                backend=backend,
                spec=problem.spec,
                testbench=problem.testbench,
                work_dir=work,
                problem_id=problem.problem_id,
                module_name=problem.module_name,
                extra_sources=list(problem.extra_sources),
                max_repairs=budget,
                lint=lint,
            )
            flags.append(result.passed)
            last = result.attempts[-1] if result.attempts else None
            check = last.check if last else None
            row = {
                "dataset": problem.dataset,
                "problem_id": problem.problem_id,
                "max_repairs": budget,
                "passed": result.passed,
                "repairs_used": result.repairs_used,
                "attempts": len(result.attempts),
                "stage": None if check is None else check.stage,
                "lint_ok": None if check is None else check.lint_ok,
                "mismatches": None if check is None else check.mismatches,
                "samples": None if check is None else check.samples,
            }
            per_problem_rows.append(row)
            print(
                f"[{problem.dataset}] repairs={budget} {problem.problem_id}: "
                f"{'PASS' if result.passed else 'FAIL'}"
            )

        summary = {
            "dataset": problems[0].dataset if problems else "",
            "backend": backend.name,
            "max_repairs": budget,
            "n_problems": len(problems),
            "n_passed": sum(1 for flag in flags if flag),
            "pass_at_1": pass_at_1(flags),
        }
        summaries.append(summary)
        print(
            f"pass@1 repairs={budget}: {summary['n_passed']}/{summary['n_problems']} "
            f"= {summary['pass_at_1']:.4f}"
        )

    write_jsonl(out_dir / "per_problem.jsonl", per_problem_rows)
    write_csv(
        out_dir / "per_problem.csv",
        per_problem_rows,
        [
            "dataset",
            "problem_id",
            "max_repairs",
            "passed",
            "repairs_used",
            "attempts",
            "stage",
            "lint_ok",
            "mismatches",
            "samples",
        ],
    )
    write_csv(
        out_dir / "summary.csv",
        summaries,
        ["dataset", "backend", "max_repairs", "n_problems", "n_passed", "pass_at_1"],
    )
    payload = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "summaries": summaries,
        "problems": [p.problem_id for p in problems],
    }
    (out_dir / "summary.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload

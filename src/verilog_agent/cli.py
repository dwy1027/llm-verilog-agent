from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from verilog_agent.bench.compare import write_comparison
from verilog_agent.bench.harness import evaluate
from verilog_agent.bench.problems import apply_subset, load_builtin, load_verilogeval
from verilog_agent.config import load_llm_config
from verilog_agent.eda.runner import tools_available
from verilog_agent.eda.sandbox import SandboxLimits
from verilog_agent.llm.factory import make_backend
from verilog_agent.paths import repo_root
from verilog_agent.pipeline import run_pipeline


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="verilog-agent",
        description="Generate Verilog from a specification and repair it with simulation feedback.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="Generate and optionally repair one module")
    _add_backend_flags(gen)
    _add_eval_flags(gen)
    gen.add_argument("--spec", required=True, help="Path to a natural-language specification")
    gen.add_argument("--tb", required=True, help="Path to a testbench")
    gen.add_argument("--ref", action="append", default=[], help="Extra source such as a golden RefModule")
    gen.add_argument("--module", default="TopModule")
    gen.add_argument("--problem-id", default="adhoc")
    gen.add_argument("--repairs", type=int, default=2)
    gen.add_argument("--out", default="work/generate")

    ev = sub.add_parser("eval", help="Run pass@1 on a problem set")
    _add_backend_flags(ev)
    _add_eval_flags(ev)
    ev.add_argument("--dataset", choices=["builtin", "verilogeval"], default="builtin")
    ev.add_argument("--repairs", default="0,2", help="Comma-separated repair budgets, e.g. 0,2")
    ev.add_argument("--limit", type=int, default=None)
    ev.add_argument("--subset", default="", help="first:N, glob:PATTERN, or comma-separated ids")
    ev.add_argument("--problems", default="", help="Comma-separated problem ids")
    ev.add_argument("--out", default="results/eval")
    ev.add_argument("--resume", action="store_true", help="Skip problems that already have result.json")
    ev.add_argument("--workers", type=int, default=1)

    demo = sub.add_parser("demo", help="Run a short generate-and-repair demo")
    _add_backend_flags(demo)
    _add_eval_flags(demo)
    demo.add_argument("--out", default="work/demo")
    demo.add_argument("--repairs", type=int, default=2)

    cmp_p = sub.add_parser("compare", help="Compare evaluation output directories")
    cmp_p.add_argument("--runs", nargs="+", required=True, help="Evaluation output directories")
    cmp_p.add_argument("--out", default="results/compare")

    sub.add_parser("tools", help="Show whether Icarus Verilog, Verilator, Yosys, and sandbox helpers are on PATH")

    args = parser.parse_args(argv)
    if args.command == "tools":
        print(json.dumps(tools_available(), indent=2))
        required = ["iverilog", "vvp", "verilator", "yosys"]
        missing = [name for name in required if not tools_available().get(name)]
        return 1 if missing else 0
    if args.command == "generate":
        return _cmd_generate(args)
    if args.command == "eval":
        return _cmd_eval(args)
    if args.command == "demo":
        return _cmd_demo(args)
    if args.command == "compare":
        return _cmd_compare(args)
    return 2


def _add_backend_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--backend", choices=["mock", "openai", "ollama", "llamacpp"], default="mock")
    parser.add_argument("--model", default=None)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-tokens", type=int, default=1536)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--mock-mode", choices=["repair", "oracle", "fail"], default="repair")


def _add_eval_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--no-lint", action="store_true")
    parser.add_argument("--no-synth", action="store_true")
    parser.add_argument("--no-diff", action="store_true", help="Omit the previous-attempt diff from repair prompts")
    parser.add_argument("--sandbox", choices=["auto", "native", "bwrap", "docker"], default="auto")
    parser.add_argument("--sandbox-memory-mb", type=int, default=2048)
    parser.add_argument("--sandbox-output-kb", type=int, default=256)


def _backend_from_args(args: argparse.Namespace):
    config = load_llm_config(
        args.backend,
        model=args.model,
        base_url=args.base_url,
        api_key=args.api_key,
        temperature=args.temperature,
        max_tokens=args.max_tokens,
        timeout_s=args.timeout,
        mock_mode=args.mock_mode,
    )
    return make_backend(config), config.model


def _sandbox_from_args(args: argparse.Namespace) -> SandboxLimits:
    return SandboxLimits(
        runner=args.sandbox,
        memory_bytes=max(256, args.sandbox_memory_mb) * 1024 * 1024,
        max_output_bytes=max(16, args.sandbox_output_kb) * 1024,
    )


def _cmd_generate(args: argparse.Namespace) -> int:
    spec = Path(args.spec).read_text(encoding="utf-8")
    backend, _model = _backend_from_args(args)
    result = run_pipeline(
        backend=backend,
        spec=spec,
        testbench=Path(args.tb),
        work_dir=Path(args.out),
        problem_id=args.problem_id,
        module_name=args.module,
        extra_sources=[Path(p) for p in args.ref],
        max_repairs=args.repairs,
        lint=not args.no_lint,
        synth=not args.no_synth,
        include_diff=not args.no_diff,
        sandbox=_sandbox_from_args(args),
    )
    print(
        json.dumps(
            {
                "passed": result.passed,
                "repairs_used": result.repairs_used,
                "synth_ok": result.synth_ok,
                "cell_count": result.cell_count,
            },
            indent=2,
        )
    )
    return 0 if result.passed else 1


def _cmd_eval(args: argparse.Namespace) -> int:
    ids = [p.strip() for p in args.problems.split(",") if p.strip()] or None
    if args.dataset == "builtin":
        problems = load_builtin(ids)
        problems_ids = apply_subset([p.problem_id for p in problems], args.subset or None)
        problems = [p for p in problems if p.problem_id in set(problems_ids)]
        if args.limit is not None:
            problems = problems[: args.limit]
    else:
        problems = load_verilogeval(ids, limit=args.limit, subset=args.subset or None)
    budgets = [int(x.strip()) for x in args.repairs.split(",") if x.strip()]
    backend, model = _backend_from_args(args)
    payload = evaluate(
        backend=backend,
        problems=problems,
        out_dir=Path(args.out),
        repair_budgets=budgets,
        lint=not args.no_lint,
        synth=not args.no_synth,
        include_diff=not args.no_diff,
        resume=args.resume,
        workers=max(1, args.workers),
        sandbox=_sandbox_from_args(args),
        model_name=model,
    )
    print(json.dumps(payload["summaries"], indent=2))
    return 0


def _cmd_demo(args: argparse.Namespace) -> int:
    problem = load_builtin(["mux2"])[0]
    print("Demo problem: mux2")
    print(problem.spec)
    backend, _model = _backend_from_args(args)
    result = run_pipeline(
        backend=backend,
        spec=problem.spec,
        testbench=problem.testbench,
        work_dir=Path(args.out),
        problem_id=problem.problem_id,
        module_name=problem.module_name,
        max_repairs=args.repairs,
        lint=True,
        synth=not args.no_synth,
        include_diff=not args.no_diff,
        sandbox=_sandbox_from_args(args),
    )
    print(f"passed={result.passed} repairs_used={result.repairs_used} attempts={len(result.attempts)}")
    print(f"synth_ok={result.synth_ok} cell_count={result.cell_count}")
    if result.final_hdl:
        print("Final module:")
        print(result.final_hdl)
    print(f"Artifacts: {Path(args.out).resolve()}")
    print(f"Repo root: {repo_root()}")
    return 0 if result.passed else 1


def _cmd_compare(args: argparse.Namespace) -> int:
    payload = write_comparison([Path(p) for p in args.runs], Path(args.out))
    print(json.dumps({"out": args.out, "n_rows": len(payload["rows"]), "plot": payload["plot"]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

from pathlib import Path

from verilog_agent.bench.harness import evaluate
from verilog_agent.bench.problems import load_builtin
from verilog_agent.config import load_llm_config
from verilog_agent.llm.factory import make_backend


def test_resume_skips_completed_problem(tmp_path: Path):
    problems = load_builtin(["and2"])
    backend = make_backend(load_llm_config("mock", mock_mode="oracle"))
    out = tmp_path / "eval"
    first = evaluate(
        backend=backend,
        problems=problems,
        out_dir=out,
        repair_budgets=[0],
        synth=True,
    )
    stamp = (out / "repairs_0" / "and2" / "result.json").stat().st_mtime
    second = evaluate(
        backend=backend,
        problems=problems,
        out_dir=out,
        repair_budgets=[0],
        synth=True,
        resume=True,
    )
    stamp2 = (out / "repairs_0" / "and2" / "result.json").stat().st_mtime
    assert first["summaries"][0]["n_passed"] == 1
    assert second["summaries"][0]["n_passed"] == 1
    assert stamp2 == stamp

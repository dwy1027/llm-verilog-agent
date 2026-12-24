import json
from pathlib import Path

from verilog_agent.bench.compare import write_comparison
from verilog_agent.cli import main


def _write_run(path: Path, *, backend: str, repairs: int, passed: int, n: int) -> None:
    path.mkdir(parents=True)
    payload = {
        "summaries": [
            {
                "dataset": "builtin",
                "backend": backend,
                "model": backend,
                "max_repairs": repairs,
                "n_problems": n,
                "n_passed": passed,
                "pass_at_1": passed / n,
                "synth_pass_rate": 1.0,
                "repair_success_rate": None if repairs == 0 else 0.0,
                "avg_prompt_tokens": 10,
                "avg_completion_tokens": 20,
                "avg_latency_s": 0.1,
            }
        ],
        "note": "mock backend scores measure pipeline plumbing only" if backend == "mock" else None,
    }
    (path / "summary.json").write_text(json.dumps(payload), encoding="utf-8")
    (path / "per_problem.jsonl").write_text("", encoding="utf-8")


def test_compare_writes_csv_markdown_and_plot(tmp_path: Path):
    a = tmp_path / "run_a"
    b = tmp_path / "run_b"
    _write_run(a, backend="llamacpp", repairs=0, passed=2, n=8)
    _write_run(b, backend="mock", repairs=2, passed=8, n=8)
    out = tmp_path / "compare"
    payload = write_comparison([a, b], out)
    assert (out / "comparison.csv").is_file()
    md = (out / "comparison.md").read_text(encoding="utf-8")
    assert "plumbing" in md.lower()
    assert payload["plot"]
    assert Path(payload["plot"]).is_file()


def test_compare_cli(tmp_path: Path):
    a = tmp_path / "run_a"
    _write_run(a, backend="llamacpp", repairs=0, passed=1, n=2)
    out = tmp_path / "cmp"
    rc = main(["compare", "--runs", str(a), "--out", str(out)])
    assert rc == 0
    assert (out / "comparison.md").is_file()

from pathlib import Path

from verilog_agent.bench.problems import load_builtin
from verilog_agent.config import load_llm_config
from verilog_agent.llm.factory import make_backend
from verilog_agent.pipeline import run_pipeline


def test_mock_repair_recovers_mux2(tmp_path: Path):
    problem = load_builtin(["mux2"])[0]
    backend = make_backend(load_llm_config("mock", mock_mode="repair"))

    first = run_pipeline(
        backend=backend,
        spec=problem.spec,
        testbench=problem.testbench,
        work_dir=tmp_path / "r0",
        problem_id=problem.problem_id,
        max_repairs=0,
    )
    assert first.passed is False

    repaired = run_pipeline(
        backend=backend,
        spec=problem.spec,
        testbench=problem.testbench,
        work_dir=tmp_path / "r2",
        problem_id=problem.problem_id,
        max_repairs=2,
    )
    assert repaired.passed is True
    assert repaired.repairs_used >= 1
    assert (tmp_path / "r2" / "final.v").is_file()


def test_mock_oracle_passes_without_repair(tmp_path: Path):
    problem = load_builtin(["and2"])[0]
    backend = make_backend(load_llm_config("mock", mock_mode="oracle"))
    result = run_pipeline(
        backend=backend,
        spec=problem.spec,
        testbench=problem.testbench,
        work_dir=tmp_path / "oracle",
        problem_id=problem.problem_id,
        max_repairs=0,
    )
    assert result.passed is True

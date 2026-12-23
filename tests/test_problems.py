from pathlib import Path

from verilog_agent.bench.problems import load_builtin
from verilog_agent.eda.runner import check_design, tools_available


def test_builtin_set_has_eight_problems():
    problems = load_builtin()
    assert len(problems) == 8
    ids = {p.problem_id for p in problems}
    assert "mux2" in ids
    assert "detect101" in ids


def test_reference_modules_pass_and_buggy_modules_fail(tmp_path: Path):
    tools = tools_available()
    assert tools["iverilog"] and tools["vvp"]
    for problem in load_builtin():
        assert problem.ref is not None
        ref = problem.ref.read_text(encoding="utf-8")
        ok = check_design(
            dut_source=ref,
            testbench=problem.testbench,
            work_dir=Path("work") / "rel_check" / problem.problem_id / "ref",
            top_module=problem.module_name,
        )
        assert ok.passed, f"{problem.problem_id} ref failed: {ok.feedback}"

        buggy_path = problem.ref.parent / "buggy.v"
        buggy = buggy_path.read_text(encoding="utf-8")
        bad = check_design(
            dut_source=buggy,
            testbench=problem.testbench,
            work_dir=tmp_path / problem.problem_id / "buggy",
            top_module=problem.module_name,
        )
        assert not bad.passed, f"{problem.problem_id} buggy unexpectedly passed"

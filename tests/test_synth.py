from pathlib import Path

from verilog_agent.eda.synth import flag_nonsynth_constructs, synthesize
from verilog_agent.eda.runner import check_design, tools_available
from verilog_agent.bench.problems import load_builtin


def test_flags_delay_and_initial():
    hdl = """
module TopModule(output reg y);
  initial y = 0;
  always #5 y = ~y;
endmodule
"""
    flags = flag_nonsynth_constructs(hdl)
    assert "delay control (#)" in flags
    assert "initial block" in flags


def test_reference_mux2_synthesizes(tmp_path: Path):
    tools = tools_available()
    assert tools["yosys"]
    problem = load_builtin(["mux2"])[0]
    dut = tmp_path / "dut.v"
    dut.write_text(problem.ref.read_text(encoding="utf-8"), encoding="utf-8")
    result = synthesize(dut_path=dut, work_dir=tmp_path, top_module="TopModule")
    assert result.available is True
    assert result.synthesizable is True
    assert result.cell_count is not None
    assert result.cell_count >= 1


def test_functional_pass_and_synth_are_separate(tmp_path: Path):
    problem = load_builtin(["mux2"])[0]
    result = check_design(
        dut_source=problem.ref.read_text(encoding="utf-8"),
        testbench=problem.testbench,
        work_dir=tmp_path / "mux2",
        top_module=problem.module_name,
        synth=True,
    )
    assert result.passed is True
    assert result.synth_ok is True
    assert result.cell_count is not None

from pathlib import Path

from verilog_agent.eda.runner import check_design
from verilog_agent.eda.sandbox import SandboxLimits, run_sandboxed


INF_LOOP_TB = """`timescale 1ns/1ps
module tb;
  initial forever #1;
endmodule
"""

HUGE_OUTPUT_TB = """`timescale 1ns/1ps
module tb;
  integer i;
  initial begin
    for (i = 0; i < 1000000; i = i + 1)
      $display("xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx");
    $finish;
  end
endmodule
"""

PASS_DUT = """module TopModule(output y);
  assign y = 1'b0;
endmodule
"""


def test_infinite_loop_simulation_is_killed(tmp_path: Path):
    tb = tmp_path / "tb.v"
    tb.write_text(INF_LOOP_TB, encoding="utf-8")
    result = check_design(
        dut_source=PASS_DUT,
        testbench=tb,
        work_dir=tmp_path / "loop",
        lint=False,
        synth=False,
        sim_timeout_s=2.0,
        sandbox=SandboxLimits(timeout_s=2.0, max_output_bytes=64 * 1024),
    )
    assert result.passed is False
    assert result.timed_out is True


def test_huge_output_is_killed(tmp_path: Path):
    tb = tmp_path / "tb.v"
    tb.write_text(HUGE_OUTPUT_TB, encoding="utf-8")
    compiled = tmp_path / "huge"
    compiled.mkdir()
    (compiled / "tb.v").write_text(HUGE_OUTPUT_TB, encoding="utf-8")
    limits = SandboxLimits(timeout_s=10.0, max_output_bytes=8 * 1024)
    compile_res = run_sandboxed(
        ["iverilog", "-g2012", "-o", "sim.vvp", "tb.v"],
        cwd=compiled,
        limits=limits,
    )
    assert compile_res.returncode == 0
    sim_res = run_sandboxed(["vvp", "sim.vvp"], cwd=compiled, limits=limits)
    assert sim_res.output_capped is True
    assert sim_res.killed is True
    assert len(sim_res.stdout.encode("utf-8")) <= 8 * 1024 + 16


def test_sandbox_runs_true(tmp_path: Path):
    result = run_sandboxed(["true"], cwd=tmp_path, limits=SandboxLimits(timeout_s=5))
    assert result.returncode == 0
    assert result.timed_out is False

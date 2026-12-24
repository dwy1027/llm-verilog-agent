from pathlib import Path

from verilog_agent.eda.diagnostics import build_structured_feedback, line_context
from verilog_agent.eda.vcd import snapshot_from_vcd
from verilog_agent.prompts import repair_user_prompt, unified_hdl_diff


DUT = """module TopModule(
  input a,
  output y
);
  assign y = a
endmodule
"""


def test_line_context_marks_error_line():
    ctx = line_context(DUT, 4)
    assert ">    4 |" in ctx
    assert "assign y = a" in ctx


def test_compile_feedback_includes_line_context(tmp_path: Path):
    text = build_structured_feedback(
        dut_source=DUT,
        work_dir=tmp_path,
        compile_text="dut.v:4: syntax error\ndut.v:4: error: Invalid module item.\n",
    )
    assert "## Compile errors" in text
    assert "dut.v:4: syntax error" in text
    assert "assign y = a" in text


def test_functional_feedback_includes_mismatch_and_vcd(tmp_path: Path):
    (tmp_path / "wave.vcd").write_text(
        "\n".join(
            [
                "$var wire 1 ! tb_mismatch $end",
                "$var wire 1 \" zero_ref $end",
                "$var wire 1 # zero_dut $end",
                "$enddefinitions $end",
                "#0",
                "0!",
                "0\"",
                "0#",
                "#5",
                "1!",
                "0\"",
                "1#",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    text = build_structured_feedback(
        dut_source=DUT,
        work_dir=tmp_path,
        sim_text=(
            "Hint: Output 'zero' has 1 mismatches. First mismatch occurred at time 5.\n"
            "Hint: Total mismatched samples is 1 out of 20 samples\n"
            "Mismatches: 1 in 20 samples\n"
            "TEST FAILED\n"
        ),
    )
    assert "## Functional failure" in text
    assert "first at time 5" in text
    assert "expected vs got" in text
    assert "zero: expected 0 got 1" in text


def test_vcd_snapshot_finds_first_mismatch():
    snap = snapshot_from_vcd(
        '$var wire 1 ! tb_mismatch $end\n$enddefinitions $end\n#0\n0!\n#10\n1!\n'
    )
    assert snap is not None
    assert snap["time"] == "10"
    assert snap["tb_mismatch"] == "1"


def test_repair_prompt_can_include_diff():
    diff = unified_hdl_diff("assign y = a;\n", "assign y = b;\n")
    prompt = repair_user_prompt("spec", "TopModule", "module TopModule; endmodule", "err", previous_diff=diff)
    assert "Structured tool feedback" in prompt
    assert "Diff versus the earlier attempt" in prompt
    assert "-assign y = a;" in prompt

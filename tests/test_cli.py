from verilog_agent.cli import main


def test_tools_command_reports_hdl_binaries(capsys):
    rc = main(["tools"])
    captured = capsys.readouterr()
    assert "iverilog" in captured.out
    assert "yosys" in captured.out
    assert rc in (0, 1)


def test_eval_mock_repair_writes_summary(tmp_path):
    out = tmp_path / "eval"
    rc = main(
        [
            "eval",
            "--dataset",
            "builtin",
            "--backend",
            "mock",
            "--mock-mode",
            "repair",
            "--repairs",
            "0,1",
            "--problems",
            "and2,mux2",
            "--out",
            str(out),
        ]
    )
    assert rc == 0
    assert (out / "summary.csv").is_file()
    assert (out / "per_problem.jsonl").is_file()
    summary = (out / "summary.csv").read_text(encoding="utf-8")
    assert "pass_at_1" in summary

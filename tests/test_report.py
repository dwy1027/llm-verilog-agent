from verilog_agent.bench.report import pass_at_1


def test_pass_at_1():
    assert pass_at_1([]) == 0.0
    assert pass_at_1([True, False, True, True]) == 0.75

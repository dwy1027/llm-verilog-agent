from verilog_agent.bench.problems import apply_subset, load_verilogeval


def test_apply_subset_first_and_glob():
    ids = ["Prob001_zero", "Prob002_m2014_q4i", "Prob010_x"]
    assert apply_subset(ids, "first:2") == ids[:2]
    assert apply_subset(ids, "glob:Prob001*") == ["Prob001_zero"]
    assert apply_subset(ids, "Prob002_m2014_q4i,Prob010_x") == [
        "Prob002_m2014_q4i",
        "Prob010_x",
    ]


def test_verilogeval_limit_if_downloaded():
    try:
        problems = load_verilogeval(limit=3)
    except FileNotFoundError:
        return
    assert len(problems) == 3
    assert problems[0].problem_id.startswith("Prob")

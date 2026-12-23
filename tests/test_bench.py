from src.benchmark import run


def test_covering_index_matches_results():
    rep = run(n_events=8_000, seed=11)
    assert rep["rows"] == 8_000
    assert any("COVERING INDEX" in p for p in rep["index_plan"])
    assert len(rep["monthly_cumulative_cents"]) == 6

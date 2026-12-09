"""TESTS.md H-series: completeness checks."""
import pytest

from job_radar import pipeline
from tests.test_state import CFG, fixture_fetcher, snapshot


def test_h1b_normal_run_passes_and_counts_add_up(tmp_path):
    r = pipeline.run(CFG, tmp_path, fetcher=fixture_fetcher())
    for s in r.stats.values():
        assert s.new + s.merged + s.skipped == s.rows > 0


def test_h1a_lost_row_aborts_without_writing(tmp_path, monkeypatch):
    pipeline.run(CFG, tmp_path, fetcher=fixture_fetcher())
    before = snapshot(tmp_path)
    real = pipeline.Ingestor.ingest
    calls = {"n": 0}

    def lossy(self, row):
        out, jid = real(self, row)
        calls["n"] += 1
        return (out, "j_does_not_exist") if calls["n"] == 7 else (out, jid)

    monkeypatch.setattr(pipeline.Ingestor, "ingest", lossy)
    with pytest.raises(pipeline.RunAborted, match="collection check failed"):
        pipeline.run(CFG, tmp_path, fetcher=fixture_fetcher(unchanged=()))
    assert snapshot(tmp_path) == before


def test_h1a_merge_that_drops_native_key_is_caught(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline.State, "reindex", lambda self, job, n=(), c=(): None)
    monkeypatch.setattr(pipeline.Ingestor, "_merge", lambda self, job, row, urls, canon: None)
    # merged rows whose keys were never recorded must be flagged, even on the seed run
    with pytest.raises(pipeline.RunAborted, match="not findable"):
        pipeline.run(CFG, tmp_path, fetcher=fixture_fetcher())
    assert not any(tmp_path.iterdir())

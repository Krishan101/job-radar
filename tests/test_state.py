"""TESTS.md S1-S9: storage safety and full runs over the real fixtures."""
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from job_radar import pipeline, state as state_mod
from job_radar.config import load_config, source_files
from job_radar.fetch import FetchResult
from job_radar.state import State, StateError, atomic_write

ET = ZoneInfo("America/New_York")
FIX = Path(__file__).parent / "fixtures" / "sources"
CFG = load_config("config.yaml")


def fixture_fetcher(overrides=None, unchanged=()):
    """Serve fixture files; overrides: {source_id: bytes}; unchanged: source ids answering 304."""
    def fetcher(src, etags):
        out = {}
        for path, _ in source_files(src):
            if src["id"] in unchanged:
                out[path] = FetchResult("unchanged")
            elif overrides and src["id"] in overrides:
                out[path] = FetchResult("ok", body=overrides[src["id"]], etag='"x"')
            else:
                out[path] = FetchResult("ok", body=(FIX / src["id"] / Path(path).name).read_bytes(), etag='"e"')
        return out
    return fetcher


def snapshot(d):
    return {p: p.read_bytes() for p in Path(d).rglob("*") if p.is_file()}


def test_s1_failed_write_keeps_old_file(tmp_path, monkeypatch):
    p = tmp_path / "a.json"
    atomic_write(p, "old")
    monkeypatch.setattr(state_mod.os, "replace", lambda *a: (_ for _ in ()).throw(OSError("disk full")))
    with pytest.raises(OSError):
        atomic_write(p, "new")
    assert p.read_text() == "old" and not (tmp_path / "a.json.tmp").exists()


def test_s2_corrupt_shard_aborts(tmp_path):
    (tmp_path / "jobs").mkdir()
    (tmp_path / "jobs" / "2026-12.json").write_text("[{broken")
    (tmp_path / "meta.json").write_text("{}")
    with pytest.raises(StateError, match="corrupt"):
        State.load(tmp_path)


def test_s3_meta_without_shards_refuses_reseed(tmp_path):
    (tmp_path / "meta.json").write_text('{"files": {}}')
    with pytest.raises(StateError, match="refusing to re-seed"):
        State.load(tmp_path)
    with pytest.raises(StateError):
        pipeline.run(CFG, tmp_path, fetcher=fixture_fetcher())


def test_s4_empty_dir_is_seed(tmp_path):
    assert State.load(tmp_path).is_new


def test_seed_then_rerun_is_stable(tmp_path):
    now = datetime(2026, 12, 9, 10, 0, tzinfo=ET)
    r1 = pipeline.run(CFG, tmp_path, now=now, fetcher=fixture_fetcher())
    jobs = State.load(tmp_path).jobs.values()
    assert r1.seed and r1.new_ids
    shown = [j for j in jobs if j["day"] != "backlog"]
    assert shown and all("2026-12-08" <= j["day"] <= "2026-12-09" for j in shown)
    assert all(j["first_seen"][:10] == j["day"] for j in shown)
    before = snapshot(tmp_path)
    r2 = pipeline.run(CFG, tmp_path, now=now, fetcher=fixture_fetcher())
    assert not r2.seed and r2.new_ids == [] and snapshot(tmp_path) == before


def test_s5_s6_sanity_check_skips_broken_file(tmp_path):
    pipeline.run(CFG, tmp_path, fetcher=fixture_fetcher())
    one_row = json.dumps(json.loads((FIX / "simplify-intern" / "listings.json").read_text())[:1]).encode()
    r = pipeline.run(CFG, tmp_path, fetcher=fixture_fetcher({"simplify-intern": one_row, "simplify-newgrad": b"[]"}))
    assert "sanity check failed (1 rows, last run 30)" in r.stats["simplify-intern"].errors[0]
    assert "sanity check failed (0 rows" in r.stats["simplify-newgrad"].errors[0]
    meta = json.loads((tmp_path / "meta.json").read_text())
    assert meta["files"]["SimplifyJobs/Summer2027-Internships/.github/scripts/listings.json"]["rows"] == 30


def test_s7_kill_switch_writes_nothing(tmp_path, monkeypatch):
    pipeline.run(CFG, tmp_path, fetcher=fixture_fetcher())
    before = snapshot(tmp_path)
    data = json.loads((FIX / "simplify-intern" / "listings.json").read_text())
    for i, x in enumerate(data):
        x["id"], x["url"], x["title"] = f"new-{i}", f"https://example.com/job/{i}", f"Role {i}"
    monkeypatch.setattr(pipeline, "KILL_SWITCH", 10)
    with pytest.raises(pipeline.RunAborted, match="likely a dedupe bug"):
        pipeline.run(CFG, tmp_path, fetcher=fixture_fetcher({"simplify-intern": json.dumps(data).encode()}))
    assert snapshot(tmp_path) == before


def test_all_sources_failing_writes_nothing(tmp_path):
    r = pipeline.run(CFG, tmp_path, fetcher=lambda src, e: {p: FetchResult("error", error="HTTP 500")
                                                               for p, _ in source_files(src)})
    assert r.all_failed and not any(tmp_path.iterdir())


def test_304_counts_as_seen(tmp_path):
    pipeline.run(CFG, tmp_path, now=datetime(2026, 12, 9, 10, tzinfo=ET), fetcher=fixture_fetcher())
    pipeline.run(CFG, tmp_path, now=datetime(2026, 12, 12, 10, tzinfo=ET),
                 fetcher=fixture_fetcher(unchanged={"jobright-swe-intern"}))
    jobs = [j for j in State.load(tmp_path).jobs.values() if "jobright-swe-intern" in j["sources"]]
    assert jobs and all(j["last_seen_day"] == "2026-12-12" for j in jobs)


def _new_row_body():
    data = json.loads((FIX / "simplify-intern" / "listings.json").read_text())
    data.append(dict(data[0], id="brand-new", url="https://example.com/j/1", title="Brand New Intern"))
    return json.dumps(data).encode()


@pytest.mark.parametrize("now,day", [
    (datetime(2026, 12, 9, 23, 50, tzinfo=ET), "2026-12-09"),    # S8: UTC is already Dec 10
    (datetime(2027, 3, 14, 3, 30, tzinfo=ET), "2027-03-14"),     # S9: day DST starts
])
def test_s8_s9_day_uses_eastern_time(tmp_path, now, day):
    pipeline.run(CFG, tmp_path, now=datetime(2026, 12, 1, 9, tzinfo=ET), fetcher=fixture_fetcher())
    r = pipeline.run(CFG, tmp_path, now=now, fetcher=fixture_fetcher({"simplify-intern": _new_row_body()}))
    job = State.load(tmp_path).jobs[r.new_ids[0]]
    assert len(r.new_ids) == 1 and job["day"] == day and r.changed_days == {day}
    assert job["first_seen"].endswith("-04:00" if now.month == 3 else "-05:00")


def test_seed_speedyapply_ages_use_commit_time(tmp_path):
    from datetime import date
    cfg = dict(CFG, start_date=date(2026, 12, 1))
    now = datetime(2026, 12, 9, 5, 30, tzinfo=ET)
    commit = datetime(2026, 12, 8, 23, 23, tzinfo=ZoneInfo("UTC"))      # 6:23 PM ET Dec 8
    pipeline.run(cfg, tmp_path / "a", now=now, fetcher=fixture_fetcher(), commit_time=lambda r, p: commit)
    pipeline.run(cfg, tmp_path / "b", now=now, fetcher=fixture_fetcher(), commit_time=None)
    a = [j for j in State.load(tmp_path / "a").jobs.values() if j["sources"][0].startswith("speedy")]
    b = [j for j in State.load(tmp_path / "b").jobs.values() if j["sources"][0].startswith("speedy")]
    zero_day = [j for j in a if j["extra"].get("age") == "0d"]
    assert zero_day and all(j["day"] == "2026-12-08" for j in zero_day)   # not Dec 9
    assert b and all(j["day"] == "backlog" for j in b)                    # unknown base: not placed

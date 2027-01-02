"""TESTS.md S10-S13, H3a, H3b and CLI behaviour. Uses fixture sources; no network."""
import json
import shutil
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from job_radar.main import main
from job_radar.state import State
from tests.test_state import FIX, fixture_fetcher, snapshot

ET = ZoneInfo("America/New_York")
DAY1 = datetime(2026, 12, 9, 5, 30, tzinfo=ET)
DAY2 = datetime(2026, 12, 9, 9, 17, tzinfo=ET)
COMMIT = datetime(2026, 12, 8, 23, 23, tzinfo=ZoneInfo("UTC"))


@pytest.fixture
def root(tmp_path):
    shutil.copy("config.yaml", tmp_path / "config.yaml")
    return tmp_path


def cli(root, *args, fetcher=None, now=DAY2):
    return main([*args, "--root", str(root)], fetcher=fetcher or fixture_fetcher(),
                commit_time=lambda r, p: COMMIT, now=now)


def with_new_rows(n):
    data = json.loads((FIX / "simplify-intern" / "listings.json").read_text())
    for i in range(n):
        data.append(dict(data[0], id=f"new-{i}", url=f"https://example.com/j/{i}", title=f"New Software Role {i} Intern"))
    return fixture_fetcher({"simplify-intern": json.dumps(data).encode()})


def test_run_without_state_requires_seed(root):
    assert cli(root, "run") == 1 and not (root / "data").exists()


def test_config_error_exit_2(root):
    (root / "config.yaml").write_text("timezone: [")
    assert cli(root, "run") == 2


def test_s12_seed_then_identical_run_changes_nothing(root, capsys):
    assert cli(root, "run", "--seed", now=DAY1) == 0
    assert (root / "README.md").exists() and (root / "data" / "meta.json").exists()
    before = snapshot(root)
    assert cli(root, "run") == 0
    assert snapshot(root) == before                                   # S10: nothing modified
    out = capsys.readouterr().out
    assert "RUN: 0 new jobs, pages changed: none" in out


def test_s11_summary_line_per_source(root, capsys):
    cli(root, "run", "--seed", now=DAY1)
    out = capsys.readouterr().out.splitlines()
    for sid in ["simplify-intern", "speedy-swe", "jobright-swe-newgrad"]:
        assert any(l.startswith(sid) and "rows=" in l and "new=" in l for l in out)


def test_s13_three_new_rows_land_on_todays_page(root):
    cli(root, "run", "--seed", now=DAY1)
    assert cli(root, "run", fetcher=with_new_rows(3)) == 0
    page = (root / "jobs" / "2026-12-09.md").read_text()
    assert all(f"New Software Role {i} Intern" in page for i in range(3))
    assert "9:17&nbsp;AM" in page
    assert "| [2026-12-09](jobs/2026-12-09.md) |" in (root / "README.md").read_text()


def test_dry_run_leaves_repo_untouched(root):
    cli(root, "run", "--seed", now=DAY1)
    before = snapshot(root)
    assert cli(root, "run", "--dry-run", fetcher=with_new_rows(2)) == 0
    assert snapshot(root) == before


def test_all_sources_failing_exit_1(root):
    from job_radar.config import source_files
    from job_radar.fetch import FetchResult
    cli(root, "run", "--seed", now=DAY1)
    dead = lambda src, e: {p: FetchResult("error", error="HTTP 503") for p, _ in source_files(src)}
    assert cli(root, "run", fetcher=dead) == 1


def test_h3a_audit_clean(root):
    cli(root, "run", "--seed", now=DAY1)
    assert cli(root, "audit") == 0
    audit = (root / "AUDIT.md").read_text()
    assert "Every listing tracked by Job Radar: **pass**" in audit and "Every day page complete" in audit
    assert "Problems: **0**" in audit and "Late catches (added only now, source date older than 1 day): **0**" in audit


def test_h3b_audit_catches_a_missed_job(root):
    cli(root, "run", "--seed", now=DAY1)
    # simulate a miss: delete one dated Simplify job from state
    shard = next((root / "data" / "jobs").glob("*.json"))
    jobs = json.loads(shard.read_text())
    victim = next(j for j in jobs if j["sources"][0] == "simplify-intern" and j["day"] == "backlog")
    shard.write_text(json.dumps([j for j in jobs if j["id"] != victim["id"]]))
    assert cli(root, "audit", now=datetime(2026, 12, 11, 9, tzinfo=ET)) == 0   # self-heals: re-added
    audit = (root / "AUDIT.md").read_text()
    assert "Late catches (added only now, source date older than 1 day): **1**" in audit
    assert victim["title"] in audit


def test_audit_fails_on_broken_source(root):
    cli(root, "run", "--seed", now=DAY1)
    broken = fixture_fetcher({"jobright-swe-intern": b"# new layout, no table"})
    assert cli(root, "audit", fetcher=broken) == 1
    assert "source jobright-swe-intern: README.md: job table header not found" in (root / "AUDIT.md").read_text()


def one_source_down(**error):
    from job_radar.fetch import FetchResult
    real = fixture_fetcher()
    return lambda src, e: {"README.md": FetchResult("error", **error)} if src["id"] == "jobright-swe-intern" else real(src, e)


def test_audit_temporary_outage_is_a_warning(root):
    cli(root, "run", "--seed", now=DAY1)
    assert cli(root, "audit", fetcher=one_source_down(error="HTTP 503", temporary=True)) == 0
    audit = (root / "AUDIT.md").read_text()
    assert "Problems: **0**" in audit and "- source jobright-swe-intern: README.md: HTTP 503" in audit


def test_audit_missing_source_still_fails(root):
    cli(root, "run", "--seed", now=DAY1)
    assert cli(root, "audit", fetcher=one_source_down(error="HTTP 404")) == 1
    assert "Problems: **1**" in (root / "AUDIT.md").read_text()


def test_audit_on_missing_state_fails_cleanly(root):
    assert cli(root, "audit") == 1
    assert "Every listing tracked by Job Radar: **FAIL**" in (root / "AUDIT.md").read_text()


def test_render_command(root):
    cli(root, "run", "--seed", now=DAY1)
    (root / "jobs" / "2026-12-08.md").unlink()
    assert cli(root, "render") == 0 and (root / "jobs" / "2026-12-08.md").exists()


def test_audit_never_uses_304_shortcut(root):
    from job_radar.config import source_files
    from job_radar.fetch import FetchResult
    cli(root, "run", "--seed", now=DAY1)
    real = fixture_fetcher()
    seen = []

    def etag_aware(src, etags):   # behaves like GitHub: 304 whenever an ETag is sent
        out = real(src, etags)
        for p, _ in source_files(src):
            if etags.get(f"{src['repo']}/{p}"):
                out[p] = FetchResult("unchanged")
        seen.append(dict(etags))
        return out

    assert cli(root, "run", fetcher=etag_aware) == 0 and any(seen)          # normal run does use ETags
    seen.clear()
    assert cli(root, "audit", fetcher=etag_aware) == 0 and not any(seen)    # audit sends none
    assert "Listings re-read from all sources: **0**" not in (root / "AUDIT.md").read_text()

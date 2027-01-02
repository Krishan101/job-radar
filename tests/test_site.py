"""TESTS.md W1-W8, W12: `mark` command, site data export, mark runs outside the concurrency group."""
import json
import re
from pathlib import Path

import yaml

from job_radar.main import main
from job_radar.relevance import hidden_reason
from job_radar.state import State
from tests.test_applied import NOW, first_dated_job
from tests.test_main import DAY1, cli, root  # noqa: F401  (root is a fixture)


def mark(root, ids, action="applied"):
    return main(["mark", "--ids", ids, "--action", action, "--root", str(root)], now=NOW)


def applied(root):
    p = root / "data" / "applied.json"
    return json.loads(p.read_text()) if p.exists() else {}


def seeded(root):
    cli(root, "run", "--seed", now=DAY1)
    return first_dated_job(root)


def test_w1_mark_applied(root):  # noqa: F811
    j = seeded(root)
    assert mark(root, j["id"]) == 0
    assert applied(root)[j["id"]]["via"] == "site"
    assert (root / "jobs" / f"{j['day']}.md").read_text().count("[✅](") == 1


def test_w2_marked_twice_recorded_once(root):  # noqa: F811
    j = seeded(root)
    mark(root, j["id"])
    before = (root / "data" / "applied.json").read_text()
    assert mark(root, f"{j['id']},{j['id']}") == 0
    assert (root / "data" / "applied.json").read_text() == before


def test_w3_unapply(root):  # noqa: F811
    j = seeded(root)
    mark(root, j["id"])
    assert mark(root, j["id"], "unapply") == 0
    assert applied(root) == {} and "[✅](" not in (root / "jobs" / f"{j['day']}.md").read_text()


def test_w4_several_ids_one_call(root):  # noqa: F811
    seeded(root)
    ids = sorted(j["id"] for j in State.load(root / "data").jobs.values() if j["day"] != "backlog")[:3]
    assert mark(root, ",".join(ids)) == 0
    assert sorted(applied(root)) == ids


def test_w5_unknown_id_skipped(root, capsys):  # noqa: F811
    j = seeded(root)
    assert mark(root, f"j_ffffffffffff,{j['id']}") == 0
    assert list(applied(root)) == [j["id"]] and "unknown job id j_ffffffffffff" in capsys.readouterr().out


def test_w6_malformed_rejected_exit_2(root):  # noqa: F811
    j = seeded(root)
    snapshot = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    for ids, action in [("j_x; rm -rf /", "applied"), ("", "applied"), (",".join([j["id"]] * 101), "applied"),
                        (f"{j['id']},j_0123456789ab$(id)", "applied"), (j["id"], "delete")]:
        assert mark(root, ids, action) == 2
    assert {p: p.read_bytes() for p in root.rglob("*") if p.is_file()} == snapshot


def test_w7_site_export_matches_state(root):  # noqa: F811
    seeded(root)
    st = State.load(root / "data")
    index = json.loads((root / "site-data" / "index.json").read_text())
    shown = {}
    for j in st.jobs.values():
        if j["day"] != "backlog" and not hidden_reason(j):
            shown.setdefault(j["day"], []).append(j)
    assert [d["day"] for d in index["days"]] == sorted(shown, reverse=True)
    for d in index["days"]:
        rows = json.loads((root / "site-data" / "days" / f"{d['day']}.json").read_text())
        assert d["new"] == len(rows) == len(shown[d["day"]])
        assert d["internship"] + d["full_time"] == d["new"]
        assert {r["id"] for r in rows} == {j["id"] for j in shown[d["day"]]}
        assert all(set(r) == {"id", "company", "title", "locations", "type", "apply_url", "added"} for r in rows)
    assert not (root / "site-data" / "days" / "backlog.json").exists()


def test_w8_export_is_deterministic(root):  # noqa: F811
    seeded(root)
    before = {p: p.read_bytes() for p in (root / "site-data").rglob("*.json")}
    assert main(["render", "--root", str(root)]) == 0
    assert {p: p.read_bytes() for p in (root / "site-data").rglob("*.json")} == before


WF = Path(__file__).resolve().parents[1] / ".github" / "workflows"


def test_w11_no_expressions_in_run_scripts():
    for f in WF.glob("*.yml"):
        for job in yaml.safe_load(f.read_text())["jobs"].values():
            for step in job["steps"]:
                assert not re.search(r"\$\{\{\s*(inputs|github\.event)\.", step.get("run", "")), (f.name, step)


def test_w12_mark_runs_outside_concurrency_group():
    wf = yaml.safe_load((WF / "job-radar.yml").read_text())
    group = wf["concurrency"]["group"]
    assert "inputs.mode == 'mark'" in group and "github.run_id" in group and "'job-radar'" in group

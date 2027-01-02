"""The website's files, and no expressions in the workflow's scripts."""
import json
import re
from pathlib import Path

import yaml

from job_radar.main import main
from job_radar.relevance import hidden_reason
from job_radar.state import State
from tests.test_main import DAY1, cli, root  # noqa: F401  (root is a fixture)


def test_site_export_matches_state(root):  # noqa: F811
    cli(root, "run", "--seed", now=DAY1)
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
        assert all(set(r) - {"terms", "seasons", "area", "same"} == {"id", "company", "title", "locations", "type", "apply_url", "added"} for r in rows)
    assert not (root / "site-data" / "days" / "backlog.json").exists()


def test_export_is_deterministic(root):  # noqa: F811
    cli(root, "run", "--seed", now=DAY1)
    before = {p: p.read_bytes() for p in (root / "site-data").rglob("*.json")}
    assert main(["render", "--root", str(root)]) == 0
    assert {p: p.read_bytes() for p in (root / "site-data").rglob("*.json")} == before


WF = Path(__file__).resolve().parents[1] / ".github" / "workflows"


def test_no_expressions_in_run_scripts():
    for f in WF.glob("*.yml"):
        for job in yaml.safe_load(f.read_text())["jobs"].values():
            for step in job["steps"]:
                assert not re.search(r"\$\{\{\s*(inputs|github\.event)\.", step.get("run", "")), (f.name, step)



"""TESTS.md W9, W10: the workflow's own push scripts racing on a local git origin (no network)."""
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from job_radar.relevance import hidden_reason
from job_radar.state import State, shard_text
from tests.test_main import DAY1, cli, root  # noqa: F401  (root is a fixture)

REPO = Path(__file__).resolve().parents[1]
WF = yaml.safe_load((REPO / ".github" / "workflows" / "job-radar.yml").read_text())


def step(job, name):
    return next(s["run"] for s in WF["jobs"][job]["steps"] if s.get("name") == name)


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def bash(cwd, script, **env):
    bindir = Path(cwd).parent / "bin"           # `python` on PATH = this interpreter
    bindir.mkdir(exist_ok=True)
    (bindir / "python").exists() or (bindir / "python").symlink_to(sys.executable)
    e = {**os.environ, "GITHUB_REF_NAME": "main", "PATH": f"{bindir}:{os.environ['PATH']}", **env}
    return subprocess.run(["bash", "-eo", "pipefail", "-c", script], cwd=cwd, env=e, capture_output=True, text=True)


def setup(root):  # noqa: F811
    cli(root, "run", "--seed", now=DAY1)
    shutil.copytree(REPO / "job_radar", root / "job_radar", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(REPO / ".gitignore", root / ".gitignore")
    git(root, "init", "-q", "-b", "main")
    git(root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "base", "--allow-empty")
    git(root, "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "seed")
    origin = root.parent / f"{root.name}-h" / "origin.git"
    origin.parent.mkdir()
    git(root.parent, "clone", "-q", "--bare", str(root), str(origin))
    st = State.load(root / "data")
    day = max(d for d in {j["day"] for j in st.jobs.values()} if d != "backlog")
    ids = sorted(j["id"] for j in st.jobs.values() if j["day"] == day and not hidden_reason(j))
    return origin, day, ids


def clone(origin, name):
    d = origin.parent / name
    git(origin.parent, "clone", "-q", str(origin), str(d))
    return d


def regular_run(d, jid):
    """What a regular run leaves before its commit step: changed data plus re-rendered pages."""
    shard = next((d / "data" / "jobs").glob("*.json"))
    jobs = json.loads(shard.read_text())
    next(j for j in jobs if j["id"] == jid)["title"] = "Software Engineer Renamed By Regular Run"
    shard.write_text(shard_text(jobs))
    assert bash(d, "python -m job_radar render").returncode == 0
    (d / "run.log").write_text("RUN: test\n")


def final_state(origin):
    d = clone(origin, "final")
    applied = json.loads((d / "data" / "applied.json").read_text())
    rerender = bash(d, "python -m job_radar render > /dev/null && git status --porcelain jobs README.md site-data")
    assert rerender.returncode == 0, rerender.stderr
    return d, applied, rerender.stdout


def test_w9_mark_and_regular_run_same_page(root):  # noqa: F811
    origin, day, ids = setup(root)
    reg = clone(origin, "regular")
    regular_run(reg, ids[0])
    mk = clone(origin, "mark")
    r = bash(mk, step("mark", "Mark and push"), JOB_IDS=ids[1], MARK_ACTION="applied")
    assert r.returncode == 0, r.stdout + r.stderr
    r = bash(reg, step("radar", "Commit if anything changed"))   # its first push is rejected
    assert r.returncode == 0 and "push rejected" in r.stdout, r.stdout + r.stderr
    d, applied, dirty = final_state(origin)
    assert ids[1] in applied and dirty == ""   # pages match the data exactly
    page = (d / "jobs" / f"{day}.md").read_text()
    assert "Software Engineer Renamed By Regular Run" in page and page.count("[✅](") == 1


def test_w10_five_racing_marks(root):  # noqa: F811
    origin, day, ids = setup(root)
    clones = [clone(origin, f"m{i}") for i in range(5)]
    reg = clone(origin, "regular")
    regular_run(reg, ids[0])
    jobs = [(c, step("mark", "Mark and push"), {"JOB_IDS": ids[i + 1], "MARK_ACTION": "applied"})
            for i, c in enumerate(clones)] + [(reg, step("radar", "Commit if anything changed"), {})]
    with ThreadPoolExecutor(6) as ex:
        results = list(ex.map(lambda a: bash(a[0], a[1], **a[2]), jobs))
    assert all(r.returncode == 0 for r in results), [r.stdout + r.stderr for r in results if r.returncode]
    d, applied, dirty = final_state(origin)
    assert set(ids[1:6]) <= set(applied) and dirty == ""
    page = (d / "jobs" / f"{day}.md").read_text()
    assert page.count("[✅](") == 5 and "Software Engineer Renamed By Regular Run" in page

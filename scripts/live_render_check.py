"""G4 / L5 live check (network): real first run (seed from start_date) into OUT_DIR, render all pages.
The H2 page check runs on every page. Usage: python3 scripts/live_render_check.py OUT_DIR [CLONES_DIR]
CLONES_DIR (optional): local clones named owner_repo, used for commit times when the GitHub API is unreachable."""
import collections, subprocess, sys, time
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from job_radar.config import load_config
from job_radar.fetch import last_commit_time
from job_radar.pipeline import run
from job_radar.render import render
from job_radar.state import State

out = Path(sys.argv[1])
cfg = load_config(Path(__file__).resolve().parents[1] / "config.yaml")
def local_commit_time(repo, path):
    d = Path(sys.argv[2]) / repo.replace("/", "_")
    out = subprocess.run(["git", "-C", str(d), "log", "-1", "--format=%cI", "--", path], capture_output=True, text=True).stdout.strip()
    return datetime.fromisoformat(out) if out else None

r = run(cfg, out / "data", commit_time=local_commit_time if len(sys.argv) > 2 else last_commit_time)
for w in r.warnings:
    if "commit time" in w: print("  warn:", w)
st = State.load(out / "data")
by = collections.Counter((j["day"], j["type"], j.get("added_precision")) for j in st.jobs.values())
print(f"seed: {len(st.jobs)} jobs tracked")
for k in sorted(by, key=str): print("  ", k, by[k])
t = time.time()
written = render(st, out)
print(f"rendered {len(written)} files in {time.time()-t:.2f}s, page check passed")
for p in written: print("  ", p.relative_to(out), f"{p.stat().st_size/1024:.0f} KB")

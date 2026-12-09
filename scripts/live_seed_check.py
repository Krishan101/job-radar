"""G3 / L4 live check (network): seed into a temp dir, report merges, rerun must add 0.
Usage: python3 scripts/live_seed_check.py"""
import collections, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from job_radar.config import load_config
from job_radar.pipeline import run
from job_radar.state import State

cfg = load_config(Path(__file__).resolve().parents[1] / "config.yaml")
d = Path(tempfile.mkdtemp())
t = time.time()
r1 = run(cfg, d)
print(f"seed: {len(r1.new_ids)} jobs in {time.time()-t:.1f}s, warnings {len(r1.warnings)}")
for sid, s in r1.stats.items():
    print(" ", s.line(sid))
jobs = State.load(d).jobs.values()
fam = lambda s: s.split("-")[0]
pairs = collections.Counter(tuple(sorted({fam(s) for s in j["sources"]})) for j in jobs)
print("jobs by source families:", dict(pairs))
print("speedy+simplify merged:", sum(1 for j in jobs if {"speedy", "simplify"} <= {fam(s) for s in j["sources"]}))
size = sum(p.stat().st_size for p in d.rglob("*.json"))
print(f"state size: {size/1e6:.1f} MB")
t = time.time()
r2 = run(cfg, d)
print(f"rerun: new={len(r2.new_ids)} in {time.time()-t:.1f}s, statuses:", {k: ",".join(v.status) for k, v in r2.stats.items()})
sys.exit(0 if len(r2.new_ids) == 0 else 1)

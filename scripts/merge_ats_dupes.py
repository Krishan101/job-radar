"""v1.1.1 one-time merge of stored duplicates (PLAN 7a). Dry run by default: prints the report, writes nothing.
Usage: python3 scripts/merge_ats_dupes.py [--apply]   (run from the repo root; --apply saves, then re-renders)"""
import collections
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from job_radar import applied as ap
from job_radar.config import load_config
from job_radar.merge import merge_duplicates
from job_radar.render import render
from job_radar.state import State

root = Path(__file__).resolve().parents[1]
st = State.load(root / "data")
applied = ap.load(root / "data")
before = collections.Counter(j["day"] for j in st.jobs.values())
was_applied = set(applied)
merged = merge_duplicates(st, applied)
after = collections.Counter(j["day"] for j in st.jobs.values())

print(f"groups merged: {len(merged)}, jobs removed: {sum(len(d) for _, d in merged)}")
print(f"{'day':12} {'before':>7} {'after':>7} {'removed':>8}")
for day in sorted(before, reverse=True):
    print(f"{day:12} {before[day]:7} {after[day]:7} {before[day] - after[day]:8}")
moved = [(k, d) for k, ds in merged for d in ds if d in was_applied]
print(f"applied marks carried over: {len(moved)}" + "".join(f"\n  {d} -> {k} (day {st.jobs[k]['day']})" for k, d in moved))
print(f"applied total: {len(was_applied)} -> {len(applied)}")
for k, ds in merged[:10]:
    j = st.jobs[k]
    print(f"  e.g. {j['company']} / {j['title']} [{j['day']}]: kept {k}, dropped {', '.join(ds)}")

if "--apply" in sys.argv:
    st.save()
    ap.save(root / "data", applied)
    written = render(State.load(root / "data"), root, site_repo=load_config(root / "config.yaml").get("site_repo"))
    print(f"saved; rendered {len(written)} files (page check passed)")
else:
    print("dry run: nothing written")

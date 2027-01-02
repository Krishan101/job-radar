"""One-time cleanup for the new dedupe (v2 step 3): replays every stored job, oldest first, through job_radar/dedupe.py.
Usage: python3 scripts/rebuild_dedupe.py [--root DIR] [--apply]   Dry run by default; --apply saves and re-renders."""
import argparse
import collections
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from job_radar import applied as ap, dedupe as dd, normalize as nz
from job_radar.config import load_config
from job_radar.relevance import hidden_reason
from job_radar.render import render
from job_radar.state import State


def split(job):
    """The old logic lumped careers.oracle.com jobs together. Keep the first; the sources re-add the others."""
    ids = {}
    for u in job["urls"]:
        if dd.link_rank(u) == 0 and dd.job_id(u):
            ids.setdefault(dd.job_id(u), u)
    if len(ids) < 3:
        return 0
    job["urls"] = job["urls"][:1]
    job["apply_url"] = job["urls"][0]
    job["native_keys"] = []          # unknown which listing they belong to; the next run adds them back
    return len(ids) - 1


def absorb(keep, drop):
    for f in ("sources", "urls", "native_keys"):
        keep[f] += [x for x in drop[f] if x not in keep[f]]
    keep["keys"] = sorted(set(keep["keys"]) | set(drop["keys"]))
    keep["last_seen_day"] = max(keep["last_seen_day"], drop["last_seen_day"])
    if keep["day"] == "backlog" != drop["day"]:      # the older copy was never on a page: keep the day that was shown
        for f in ("day", "first_seen", "added_precision"):
            keep[f] = drop[f]
    if hidden_reason(keep) and not hidden_reason(drop):      # the older copy has a title the filter hides
        for f in ("title", "fuzzy_key", "locations"):
            keep[f] = drop[f]
    keep["apply_url"] = min([keep["apply_url"], *keep["urls"]], key=dd.link_rank)


def replay(data_dir, jobs, gone, why):
    """One pass, oldest job first. Repeats go into gone / why, the rest into a new state."""
    st = State(data_dir)
    for job in sorted(jobs, key=lambda j: (j["first_seen"], j["id"])):
        job["keys"] = sorted(set(job.get("keys", [])).union(*(dd.keys(u, job["company"], job["title"]) for u in job["urls"])))
        keep, rule = next((st.jobs[st.by_key[k]] for k in job["keys"] if k in st.by_key), None), "job id"
        if keep is None:
            keep, rule = dd.same_listing(
                st, job["fuzzy_key"], job["title"], job["locations"], job["urls"], job["first_seen"][:10],
                lambda k, first=job["first_seen"][:10]: k["last_seen_day"] > first), "title"
        if keep is None:
            st.add(job)
            continue
        absorb(keep, job)
        st.reindex(keep, job["native_keys"], job["keys"])
        gone[job["id"]], why[job["id"]] = keep["id"], rule
    return st


def rebuild(data_dir, applied):
    """Returns (new state, {dropped id: kept id}, {dropped id: rule}, number of jobs split off)."""
    shards = sorted((Path(data_dir) / "jobs").glob("*.json"))
    jobs = [j for p in shards for j in json.loads(p.read_text())]
    for job in jobs:
        job.pop("canonical_urls", None)
        job["fuzzy_key"] = nz.fuzzy_key(job["company"], job["title"])
    freed, gone, why, before = sum(split(j) for j in jobs), {}, {}, -1
    while len(gone) != before:             # a merge can reveal that two kept jobs are the same one
        before = len(gone)
        st = replay(data_dir, jobs, gone, why)
        jobs = list(st.jobs.values())

    def final(jid):
        while jid in gone:
            jid = gone[jid]
        return jid
    gone = {d: final(d) for d in gone}
    for d in [d for d in applied if d in gone]:
        applied.setdefault(gone[d], applied.pop(d))
    st.meta = json.loads((Path(data_dir) / "meta.json").read_text())
    for f in st.meta["files"].values():
        f["job_ids"] = sorted({gone.get(i, i) for i in f.get("job_ids", [])})
    st.dirty_months = {p.stem for p in shards}
    return st, gone, why, freed


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--root", default=".")
    args.add_argument("--apply", action="store_true")
    args = args.parse_args()
    root = Path(args.root)
    applied = ap.load(root / "data")
    st, gone, why, freed = rebuild(root / "data", applied)
    print(f"jobs kept {len(st.jobs)}, merged {len(gone)} {dict(collections.Counter(why.values()))}, split off {freed}, applied {len(applied)}")
    if args.apply:
        st.save()
        ap.save(root / "data", applied)
        written = render(State.load(root / "data"), root, site_repo=load_config(root / "config.yaml").get("site_repo"))
        print(f"saved; rendered {len(written)} files (page check passed)")

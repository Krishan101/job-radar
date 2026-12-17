"""v1.1.1 one-time merge (PLAN 7a): stored jobs sharing a job-system key become one job. Idempotent."""
from . import normalize as nz
from .pipeline import url_rank


def ats_keys(job):
    return {k for k in (nz.ats_key(u, job["company"]) for u in job["urls"]) if k}


def groups(st):
    """Lists of job ids that share any job-system key (transitively), each sorted kept-first."""
    parent = {jid: jid for jid in st.jobs}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    owner = {}
    for jid, job in st.jobs.items():
        for k in ats_keys(job):
            if k in owner:
                parent[find(jid)] = find(owner[k])
            else:
                owner[k] = jid
    out = {}
    for jid in st.jobs:
        out.setdefault(find(jid), []).append(jid)
    first = lambda jid: (st.jobs[jid]["first_seen"], jid)
    return [sorted(g, key=first) for g in out.values() if len(g) > 1]


def merge_duplicates(st, applied):
    """Merge each group into its first-seen job; add job-system keys to every job's canonical_urls.
    Mutates st (jobs, meta, dirty months) and applied. Returns [(kept_id, [dropped_ids])]."""
    merged = []
    for g in groups(st):
        keep, drop = st.jobs[g[0]], [st.jobs[jid] for jid in g[1:]]
        for d in drop:
            for f in ("sources", "urls", "native_keys"):
                keep[f] += [x for x in d[f] if x not in keep[f]]
            keep["canonical_urls"] = sorted(set(keep["canonical_urls"]) | set(d["canonical_urls"]))
            keep["last_seen_day"] = max(keep["last_seen_day"], d["last_seen_day"])
            if d["id"] in applied:
                mark = applied.pop(d["id"])
                applied.setdefault(keep["id"], mark)
            st.touch(d)
            del st.jobs[d["id"]]
        best = min(keep["urls"], key=url_rank)
        if url_rank(best) < url_rank(keep["apply_url"]):
            keep["apply_url"] = best
        st.touch(keep)
        merged.append((keep["id"], [d["id"] for d in drop]))
    remap = {d: k for k, ds in merged for d in ds}
    for f in st.meta["files"].values():
        f["job_ids"] = sorted({remap.get(j, j) for j in f.get("job_ids", [])})
    for job in st.jobs.values():
        keys = ats_keys(job) - set(job["canonical_urls"])
        if keys:
            job["canonical_urls"] = sorted(set(job["canonical_urls"]) | keys)
            st.touch(job)
    return merged

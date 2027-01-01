"""One run: fetch -> parse -> sanity check -> dedupe into state -> save. Rendering is separate (M4)."""
import re
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from . import normalize as nz
from .adapters import FormatError, get_adapter
from .config import source_files
from .fetch import fetch_source
from .resolve import resolve_short_link
from .state import State

MIN_RATIO = 0.2          # A10: a file dropping >80% vs last run is treated as broken
KILL_SWITCH = 2000       # G4: max new jobs in one normal run
MAX_RESOLVES = 200       # A12: short-link lookups per run


class RunAborted(Exception):
    pass


@dataclass
class SourceStats:
    status: list = field(default_factory=list)
    rows: int = 0
    new: int = 0
    merged: int = 0
    skipped: int = 0
    errors: list = field(default_factory=list)
    outages: list = field(default_factory=list)   # the subset of errors that are temporary

    def line(self, sid):
        st = ",".join(self.status)
        err = f" errors={'; '.join(self.errors)}" if self.errors else ""
        return f"{sid:22} {st:20} rows={self.rows:<6} new={self.new:<5} merged={self.merged:<5} skipped={self.skipped}{err}"


@dataclass
class RunResult:
    seed: bool
    stats: dict
    new_ids: list
    changed_days: set
    all_failed: bool
    warnings: list


def posted(row, now):
    """The source's own posted date: (date, exact datetime or None), or (None, None) if unknown."""
    x = row.extra
    if x.get("posted_epoch"):
        dt = datetime.fromtimestamp(x["posted_epoch"], now.tzinfo)
        return dt.date(), dt
    m = re.fullmatch(r"(\d+)d", (x.get("age") or "").strip())
    if m:   # speedyapply: age is relative to when their file was generated, not to now
        base = x.get("age_base")
        return (date.fromisoformat(base) - timedelta(days=int(m.group(1))), None) if base else (None, None)
    try:
        d = datetime.strptime(f"{(x.get('posted_raw') or '').strip()} {now.year}", "%b %d %Y").date()
    except ValueError:
        return None, None
    return (d.replace(year=d.year - 1) if d > now.date() else d), None


def url_rank(url):
    return 1 if nz.is_aggregator(url) else 0


class Ingestor:
    def __init__(self, state, cfg, now, seed, resolver):
        self.st, self.cfg, self.now, self.seed, self.resolver = state, cfg, now, seed, resolver
        self.today = now.date().isoformat()
        self.window = cfg["fuzzy_window_days"]
        self.start = cfg.get("start_date")
        self.resolves = 0
        self.new_ids, self.changed_days, self.warnings = [], set(), []

    def _fuzzy_match(self, fkey, locs, aggregator_only):
        """The single matching job, or None. Ambiguous (2+ candidates) -> None: a duplicate beats a hidden job."""
        found = []
        for jid in self.st.by_fuzzy.get(fkey, []):
            job = self.st.jobs[jid]
            job_agg_only = all(nz.is_aggregator(u) for u in job["urls"])
            if not (aggregator_only or job_agg_only):
                continue  # both have direct links that differ: different jobs (D3)
            if (date.fromisoformat(self.today) - date.fromisoformat(job["last_seen_day"])).days > self.window:
                continue
            a, b = nz.cities(locs), nz.cities(job["locations"])
            if a and b and not (a & b):
                continue
            found.append(job)
        return found[0] if len(found) == 1 else None

    def ingest(self, row):
        """Returns ('skipped'|'new'|'merged', job_id)."""
        title = nz.clean_title(row.title)
        if nz.excluded(title, self.cfg["exclude_title_keywords"]):
            return "skipped", None
        company = nz.clean_text(row.company)
        locs = [nz.clean_text(l) for l in row.locations if nz.clean_text(l)]
        urls = [row.url]

        job = self.st.jobs.get(self.st.by_native.get(row.native_key)) if row.native_key else None
        if job is None and row.short_link and not self.seed and self.resolves < MAX_RESOLVES:
            self.resolves += 1
            target = self.resolver(row.url)
            if target:
                urls.append(target)
        canon = [nz.canonical_url(u) for u in urls]
        canon += [k for k in (nz.ats_key(u, company) for u in urls) if k]   # 7a: indexed like a canonical URL
        if job is None:
            job = next((self.st.jobs[self.st.by_url[c]] for c in canon if c in self.st.by_url), None)
        fkey = nz.fuzzy_key(company, title)
        if job is None:
            agg_only = all(nz.is_aggregator(u) for u in urls)
            job = self._fuzzy_match(fkey, locs, agg_only)

        if job is None:
            return "new", self._create(row, company, title, locs, urls, canon, fkey)
        self._merge(job, row, urls, canon)
        return "merged", job["id"]

    def _create(self, row, company, title, locs, urls, canon, fkey):
        key = row.native_key or canon[0]
        first_seen, day, precision = self.now, self.today, "time"
        if self.seed:
            day = "backlog"   # recorded so it is never "new" later, but not shown
            pd, exact = posted(row, self.now)
            if pd and self.start and pd >= self.start:
                pd = min(pd, self.now.date())
                day = pd.isoformat()
                if exact and exact <= self.now:
                    first_seen = exact
                else:
                    first_seen, precision = datetime.combine(pd, time(0), self.now.tzinfo), "date"
        job = {
            "id": self.st.new_id(key), "company": company, "title": title, "locations": locs,
            "type": row.type, "apply_url": min(urls, key=url_rank), "urls": urls,
            "canonical_urls": sorted(set(canon)), "native_keys": [row.native_key] if row.native_key else [],
            "fuzzy_key": fkey, "sources": [row.source], "extra": row.extra,
            "first_seen": first_seen.isoformat(timespec="seconds"), "added_precision": precision,
            "day": day, "last_seen_day": self.today,
        }
        self.st.add(job)
        self.new_ids.append(job["id"])
        self.changed_days.add(job["day"])
        return job["id"]

    def _merge(self, job, row, urls, canon):
        changed = False
        if row.source not in job["sources"]:
            job["sources"].append(row.source)
            changed = True
        if row.type != job["type"]:
            self.warnings.append(f"type conflict for {job['id']}: kept {job['type']}, {row.source} says {row.type}")
        new_native = [row.native_key] if row.native_key and row.native_key not in job["native_keys"] else []
        new_urls = [u for u in urls if u not in job["urls"]]
        new_canon = [c for c in canon if c not in job["canonical_urls"]]
        if new_native or new_urls or new_canon:
            job["native_keys"] += new_native
            job["urls"] += new_urls
            job["canonical_urls"] = sorted(set(job["canonical_urls"]) | set(new_canon))
            self.st.reindex(job, new_native, new_canon)
            changed = True
        best = min(job["urls"], key=url_rank)
        if url_rank(best) < url_rank(job["apply_url"]):
            job["apply_url"] = best
            changed = True
        if changed:
            self.changed_days.add(job["day"])
        self.mark_seen(job, force=changed)

    def mark_seen(self, job, force=False):
        if job["last_seen_day"] != self.today:
            job["last_seen_day"] = self.today
            force = True
        if force:
            self.st.touch(job)


def collection_check(st, stats, audit):
    """H1: every parsed row is accounted for and findable in state. Raises RunAborted otherwise."""
    problems = [f"{sid}: new+merged+skipped={s.new + s.merged + s.skipped} != rows={s.rows}"
                for sid, s in stats.items() if s.new + s.merged + s.skipped != s.rows]
    for row, jid in audit:
        job = st.jobs.get(jid)
        found = job is not None and (row.native_key in job["native_keys"] if row.native_key
                                     else nz.canonical_url(row.url) in job["canonical_urls"])
        if not found:
            problems.append(f"{row.source}: '{row.company} / {row.title}' not findable in state")
    if problems:
        raise RunAborted("collection check failed, nothing written:\n  " + "\n  ".join(problems[:20]))


def run(cfg, data_dir, now=None, fetcher=fetch_source, resolver=resolve_short_link, seed_ok=True, commit_time=None,
        ignore_etags=False):
    """Execute one run. Raises StateError / RunAborted without writing anything.
    commit_time(repo, path) -> datetime|None dates speedyapply ages on the seed run (None: those rows are not dated)."""
    tz = ZoneInfo(cfg["timezone"])
    now = (now or datetime.now(tz)).astimezone(tz)
    st = State.load(data_dir)
    seed = st.is_new
    if seed and not seed_ok:
        raise RunAborted("no state found and seeding not allowed")
    ing = Ingestor(st, cfg, now, seed, resolver)
    stats, new_meta, failed_files, total_files, audit = {}, {}, 0, 0, []

    for src in cfg["sources"]:
        s = stats[src["id"]] = SourceStats()
        etags = {} if ignore_etags else {k: v.get("etag") for k, v in st.meta["files"].items()}
        results = fetcher(src, etags)
        for path, type_ in source_files(src):
            total_files += 1
            key = f"{src['repo']}/{path}"
            prev = st.meta["files"].get(key, {})
            r = results[path]
            if r.status == "error":
                s.status.append("error"); s.errors.append(f"{path}: {r.error}"); failed_files += 1
                if r.temporary:
                    s.outages.append(s.errors[-1])
                continue
            if r.status == "unchanged":
                s.status.append("304")
                for jid in prev.get("job_ids", []):
                    if jid in st.jobs:
                        ing.mark_seen(st.jobs[jid])
                continue
            warnings = []
            try:
                rows = get_adapter(src["adapter"]).parse(src, path, type_, r.body, warnings)
            except FormatError as e:
                s.status.append("error"); s.errors.append(str(e)); failed_files += 1
                continue
            ing.warnings += warnings
            if seed and src["adapter"] == "speedyapply_md":
                base = commit_time(src["repo"], path) if commit_time else None
                if base is None:
                    ing.warnings.append(f"{key}: commit time unknown, its ages are not used for placement")
                for row in rows:
                    row.extra["age_base"] = base.astimezone(tz).date().isoformat() if base else None
            prev_rows = prev.get("rows", 0)
            if not rows or (prev_rows and len(rows) < prev_rows * MIN_RATIO):
                s.status.append("error")
                s.errors.append(f"{path}: sanity check failed ({len(rows)} rows, last run {prev_rows})")
                failed_files += 1
                continue
            s.status.append("ok")
            s.rows += len(rows)
            ids = set()
            for row in rows:
                outcome, jid = ing.ingest(row)
                if outcome == "skipped":
                    s.skipped += 1
                    continue
                setattr(s, outcome, getattr(s, outcome) + 1)
                ids.add(jid)
                audit.append((row, jid))
            new_meta[key] = {"etag": r.etag, "rows": len(rows), "job_ids": sorted(ids)}

    collection_check(st, stats, audit)
    all_failed = failed_files == total_files
    if all_failed:
        return RunResult(seed, stats, [], set(), True, ing.warnings)
    if not seed and len(ing.new_ids) > KILL_SWITCH:
        raise RunAborted(f"{len(ing.new_ids)} new jobs in one run (limit {KILL_SWITCH}): likely a dedupe bug, nothing written")
    st.meta["files"].update(new_meta)
    st.save()
    return RunResult(seed, stats, ing.new_ids, ing.changed_days, False, ing.warnings)

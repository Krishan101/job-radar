"""Job store: monthly JSON shards + meta.json, indexed for dedupe. Writes are atomic."""
import hashlib
import json
import os
from pathlib import Path


class StateError(Exception):
    pass


def atomic_write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def shard_text(jobs):
    """One job per line: small, readable git diffs."""
    lines = [json.dumps(j, sort_keys=True, ensure_ascii=False) for j in jobs]
    return "[\n" + ",\n".join(lines) + "\n]\n"


class State:
    def __init__(self, data_dir):
        self.dir = Path(data_dir)
        self.jobs = {}
        self.meta = {"version": 1, "files": {}}
        self.by_native, self.by_url, self.by_fuzzy = {}, {}, {}
        self.dirty_months = set()
        self.is_new = True

    @property
    def shard_dir(self):
        return self.dir / "jobs"

    @property
    def meta_path(self):
        return self.dir / "meta.json"

    @classmethod
    def load(cls, data_dir):
        st = cls(data_dir)
        shards = sorted(st.shard_dir.glob("*.json")) if st.shard_dir.exists() else []
        has_meta = st.meta_path.exists()
        if not shards and not has_meta:
            return st  # first run: seed
        if has_meta and not shards:
            raise StateError("meta.json exists but no job shards: refusing to re-seed. Restore data/jobs/.")
        if shards and not has_meta:
            raise StateError("job shards exist but meta.json is missing: refusing to continue.")
        try:
            st.meta = json.loads(st.meta_path.read_text())
        except ValueError as e:
            raise StateError(f"meta.json is corrupt: {e}")
        for p in shards:
            try:
                jobs = json.loads(p.read_text())
            except ValueError as e:
                raise StateError(f"{p.name} is corrupt: {e}")
            if not isinstance(jobs, list) or not jobs:
                raise StateError(f"{p.name} is empty or not a list")
            for j in jobs:
                if not all(k in j for k in ("id", "day", "first_seen", "last_seen_day")):
                    raise StateError(f"{p.name}: job missing required fields: {str(j)[:80]}")
                st._index(j)
        st.is_new = False
        return st

    def _index(self, job):
        self.jobs[job["id"]] = job
        for k in job["native_keys"]:
            self.by_native[k] = job["id"]
        for u in job["canonical_urls"]:
            self.by_url[u] = job["id"]
        self.by_fuzzy.setdefault(job["fuzzy_key"], []).append(job["id"])

    def new_id(self, key):
        base = "j_" + hashlib.sha1(key.encode()).hexdigest()[:12]
        jid, n = base, 1
        while jid in self.jobs:
            n += 1
            jid = f"{base}_{n}"
        return jid

    def add(self, job):
        self._index(job)
        self.touch(job)

    def reindex(self, job, native_keys=(), canonical_urls=()):
        for k in native_keys:
            self.by_native[k] = job["id"]
        for u in canonical_urls:
            self.by_url[u] = job["id"]

    def touch(self, job):
        self.dirty_months.add(job["first_seen"][:7])

    def save(self):
        """Write changed shards, then meta. Crash between the two is safe: the next run refetches."""
        months = {}
        for j in self.jobs.values():
            months.setdefault(j["first_seen"][:7], []).append(j)
        for m in sorted(self.dirty_months):
            jobs = sorted(months[m], key=lambda j: (j["first_seen"], j["id"]))
            atomic_write(self.shard_dir / f"{m}.json", shard_text(jobs))
        atomic_write(self.meta_path, json.dumps(self.meta, indent=1, sort_keys=True) + "\n")
        self.dirty_months.clear()
        self.is_new = False

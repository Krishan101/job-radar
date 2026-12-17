"""Applied tracking: "applied:" / "unapply:" issues opened by the repo owner -> data/applied.json."""
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

from .state import atomic_write

TITLE = re.compile(r"^(applied|unapply):\s*(j_[0-9a-f]{12}(?:_\d+)?)\b")
API = "https://api.github.com"
ID = re.compile(r"j_[0-9a-f]{12}(?:_\d+)?")
MAX_MARK_IDS = 100


def load(data_dir):
    p = Path(data_dir) / "applied.json"
    return json.loads(p.read_text()) if p.exists() else {}


def save(data_dir, applied):
    atomic_write(Path(data_dir) / "applied.json", json.dumps(applied, indent=1, sort_keys=True) + "\n")


def parse_title(title):
    m = TITLE.match((title or "").strip())
    return (m.group(1), m.group(2)) if m else None


def _call(method, url, token, body=None, opener=urllib.request.urlopen):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "job-radar",
               "Authorization": f"Bearer {token}"}
    data = json.dumps(body).encode() if body is not None else None
    with opener(urllib.request.Request(url, data=data, method=method, headers=headers), timeout=30) as r:
        return json.loads(r.read() or b"null")


def open_issues(repo, token, opener=urllib.request.urlopen):
    items = _call("GET", f"{API}/repos/{repo}/issues?state=open&per_page=100", token, opener=opener)
    return [i for i in items if "pull_request" not in i]


def process(issues, owner, state, applied, now):
    """Apply owner's issues to `applied`. Returns (changed_days, done) where done = [(issue_number, message)]."""
    changed, done = set(), []
    for issue in sorted(issues, key=lambda i: i["number"]):
        if issue["user"]["login"].lower() != owner.lower():
            continue                      # public repo: only the owner can mark jobs
        parsed = parse_title(issue["title"])
        if not parsed:
            continue                      # not ours; leave it alone
        action, jid = parsed
        job = state.jobs.get(jid)
        if job is None:
            done.append((issue["number"], f"Unknown job id `{jid}`, nothing changed."))
            continue
        if action == "applied":
            if jid not in applied:
                applied[jid] = {"at": now.isoformat(timespec="seconds"), "issue": issue["number"]}
                changed.add(job["day"])
            done.append((issue["number"], f"Marked as applied: {job['company']} / {job['title']}"))
        else:
            if applied.pop(jid, None):
                changed.add(job["day"])
            done.append((issue["number"], f"Unmarked: {job['company']} / {job['title']}"))
    return changed, done


def mark(ids, action, state, applied, now):
    """Site buttons: apply `action` to validated ids. Returns (changed_days, message lines)."""
    changed, lines = set(), []
    for jid in dict.fromkeys(ids):
        job = state.jobs.get(jid)
        if job is None:
            lines.append(f"  unknown job id {jid}, skipped")
            continue
        if action == "applied" and jid not in applied:
            applied[jid] = {"at": now.isoformat(timespec="seconds"), "via": "site"}
            changed.add(job["day"])
        elif action == "unapply" and applied.pop(jid, None):
            changed.add(job["day"])
        lines.append(f"  {action}: {job['company']} / {job['title']}")
    return changed, lines


def close(repo, token, done, opener=urllib.request.urlopen):
    """Comment on and close each processed issue. Returns the numbers that failed."""
    failed = []
    for number, message in done:
        try:
            _call("POST", f"{API}/repos/{repo}/issues/{number}/comments", token, {"body": message}, opener)
            _call("PATCH", f"{API}/repos/{repo}/issues/{number}", token,
                  {"state": "closed", "state_reason": "completed"}, opener)
        except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError) as e:
            failed.append(number)
            print(f"could not close #{number}: {e}")
    return failed


def env_repo():
    return os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_TOKEN")

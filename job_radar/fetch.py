"""Fetch source files from GitHub with ETag, retries and per-source error isolation."""
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime

from .config import source_files

RAW_URL = "https://raw.githubusercontent.com/{repo}/HEAD/{path}"
RETRY_STATUS = {429, 500, 502, 503, 504}
BACKOFF = (2, 8)  # waits between the 3 tries


@dataclass
class FetchResult:
    status: str          # "ok" | "unchanged" | "error"
    body: bytes = None
    etag: str = None
    error: str = None
    temporary: bool = False   # outage worth retrying later (timeout, 429, 5xx), not a lasting problem


def raw_url(repo, path):
    return RAW_URL.format(repo=repo, path=path)


def timeout_for(path):
    return 60 if path.endswith(".json") else 30


def fetch(url, etag=None, timeout=30, opener=urllib.request.urlopen, sleep=time.sleep):
    headers = {"User-Agent": "job-radar"}
    if etag:
        headers["If-None-Match"] = etag
    last_error, temporary = None, True
    for attempt in range(len(BACKOFF) + 1):
        if attempt:
            sleep(BACKOFF[attempt - 1])
        try:
            with opener(urllib.request.Request(url, headers=headers), timeout=timeout) as resp:
                return FetchResult("ok", body=resp.read(), etag=resp.headers.get("ETag"))
        except urllib.error.HTTPError as e:
            if e.code == 304:
                return FetchResult("unchanged", etag=etag)
            last_error = f"HTTP {e.code}"
            if e.code not in RETRY_STATUS:
                temporary = False
                break
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last_error = f"{type(e).__name__}: {getattr(e, 'reason', e)}"
    return FetchResult("error", error=last_error, temporary=temporary)


def fetch_source(source, etags, **kw):
    """Fetch every file of one source. Returns {path: FetchResult}. Never raises."""
    results = {}
    for path, _type in source_files(source):
        key = f"{source['repo']}/{path}"
        try:
            results[path] = fetch(raw_url(source["repo"], path), etags.get(key),
                                  timeout=timeout_for(path), **kw)
        except Exception as e:  # isolation: one bad source never stops the run
            results[path] = FetchResult("error", error=f"{type(e).__name__}: {e}")
    return results


def last_commit_time(repo, path, opener=urllib.request.urlopen):
    """Time of the last commit touching path (GitHub API), or None. Used once, on the first run."""
    url = f"https://api.github.com/repos/{repo}/commits?path={path}&per_page=1"
    headers = {"User-Agent": "job-radar", "Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    try:
        with opener(urllib.request.Request(url, headers=headers), timeout=30) as resp:
            return datetime.fromisoformat(json.loads(resp.read())[0]["commit"]["committer"]["date"])
    except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError, KeyError, IndexError, TypeError):
        return None

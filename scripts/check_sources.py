"""Checks by hand that every listing in every source is stored: python scripts/check_sources.py

It shares no code with job_radar on purpose, so a mistake in the real readers cannot hide here. Exit code 1 if anything is missing.
Run `git pull` first. Listings added to a source in the last 15 minutes can show as missing."""
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
NOISE = {"ref", "source", "src", "gh_src", "lever-source", "embed", "mobile", "needsredirect", "icims", "ats", "lang", "nl", "fr", "oga", "cid"}


def same_link(url):
    s = urllib.parse.urlsplit(html.unescape(url.strip()))
    query = sorted((k, v) for k, v in urllib.parse.parse_qsl(s.query, keep_blank_values=True) if not k.startswith("utm_") and k not in NOISE)
    return s.netloc.lower().removeprefix("www.") + s.path.rstrip("/") + "?" + urllib.parse.urlencode(query) + (s.fragment if "oracle" in s.netloc else "")


def listings(source, path, text):
    """[(link, id in the source or None, label)]"""
    if path.endswith(".json"):
        owner = source["repo"].split("/")[0].lower()
        return [(x["url"], f"{owner}:{x['id']}", f"{x['company_name']} / {x['title']}") for x in json.loads(text)
                if x.get("active") and x.get("is_visible", True) and str(x.get("url", "")).strip().startswith("http")]
    found = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        jobright = re.search(r"\]\((https?://jobright\.ai/jobs/info/([0-9a-f]{24})[^)\s]*)\)", line)
        apply = re.findall(r'href="(https?://[^"]+)"', line.split("|", 3)[-1])
        if jobright:
            found.append((jobright[1], f"jobright:{jobright[2]}", line[:70]))
        elif apply:
            found.append((apply[0], None, re.sub("<[^>]+>", "", line)[:70]))
    return found


def main():
    jobs = [j for f in (ROOT / "data" / "jobs").glob("*.json") for j in json.loads(f.read_text(encoding="utf-8"))]
    links = {same_link(u) for j in jobs for u in j["urls"]}
    ids = {n for j in jobs for n in j["native_keys"]}
    bad = 0
    print(f"{'source':22}{'listed':>8}{'missing':>9}")
    for source in yaml.safe_load((ROOT / "config.yaml").read_text())["sources"]:
        found = []
        for path in source.get("files") or [source["path"]]:
            with urllib.request.urlopen(f"https://raw.githubusercontent.com/{source['repo']}/HEAD/{path}", timeout=60) as r:
                found += listings(source, path, r.read().decode())
        missing = [(label, url) for url, native, label in found if native not in ids and same_link(url) not in links]
        bad += len(missing) + (not found)
        print(f"{source['id']:22}{len(found):8}{len(missing):9}")
        for label, url in missing[:5]:
            print("   missing:", label, url)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

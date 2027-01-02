"""Is every open job of every job board stored? Runs every day after the audit, or by hand: python scripts/check_sources.py

Reads the boards' data files and the pages people see on GitHub. It shares no code with job_radar on purpose, so a mistake in the
real readers cannot hide here. Exit code 1 if anything is missing. By hand: `git pull` first, and a job added in the last
15 minutes can show as missing."""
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
BOARD_PAGES = {        # the pages made from the data files; the other sources are read from their pages anyway
    "simplify-intern": ["README.md", "README-Off-Season.md"], "simplify-newgrad": ["README.md"],
    "vansh-intern": ["README.md", "OFFSEASON_README.md"], "vansh-newgrad": ["README.md", "Canada.md"]}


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


def page_rows(text):
    """[(all links, label)] of the open jobs on a board's page. Closed jobs have a lock."""
    rows = re.findall(r"<tr>.*?</tr>", text, re.S) + [line for line in text.splitlines() if line.startswith("|")]
    found = [(re.findall(r'https?://[^\s"<>)]+', row), " ".join(re.sub(r"<[^>]+>", " ", row).split())[:90]) for row in rows if "🔒" not in row]
    return [(links, label) for links, label in found if links]


def download(repo, path):
    with urllib.request.urlopen(f"https://raw.githubusercontent.com/{repo}/HEAD/{path}", timeout=60) as r:
        return r.read().decode()


def main():
    jobs = [j for f in (ROOT / "data" / "jobs").glob("*.json") for j in json.loads(f.read_text(encoding="utf-8"))]
    links = {same_link(u) for j in jobs for u in j["urls"]}
    short = {u.split("?")[0] for u in links if u.startswith("go.vansh.nyc/")}
    ids = {n for j in jobs for n in j["native_keys"]}
    bad = 0
    print(f"{'source':22}{'listed':>8}{'on page':>9}{'missing':>9}")
    for source in yaml.safe_load((ROOT / "config.yaml").read_text())["sources"]:
        found = []
        for path in source.get("files") or [source["path"]]:
            found += listings(source, path, download(source["repo"], path))
        missing = [(label, url) for url, native, label in found if native not in ids and same_link(url) not in links]
        seen = 0
        for page in BOARD_PAGES.get(source["id"], []):
            rows = page_rows(download(source["repo"], page))
            seen += len(rows)
            missing += [(f"{page}: {label}", urls[-1]) for urls, label in rows
                        if not any(same_link(u) in links or same_link(u).split("?")[0] in short
                                   or f"simplifyjobs:{u.split('simplify.jobs/p/')[-1][:36]}" in ids for u in urls)]
            bad += not rows                                       # a page without jobs: its layout has changed
        bad += len(missing) + (not found)
        print(f"{source['id']:22}{len(found):8}{seen or '-':>9}{len(missing):9}")
        for label, url in missing[:5]:
            print("   missing:", label, url)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

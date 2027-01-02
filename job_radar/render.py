"""Render day pages, the backlog and the README index from state. Includes the H2 page check."""
import csv
import io
import json
import urllib.parse
from datetime import date, datetime
from pathlib import Path

from .normalize import cities, region, same_term
from .relevance import hidden_reason
from .state import atomic_write

MAX_ROWS = 1000
SECTIONS = [("internship", "Internships"), ("full_time", "Full-time")]
HEADER = "| Company | Role | Location | Added | Apply |\n|---|---|---|---|---|"
HEADER_APPLIED = "| Company | Role | Location | Added | Apply | Applied |\n|---|---|---|---|---|:---:|"


class PageCheckError(Exception):
    pass


def esc(s):
    s = " ".join(str(s).split())
    for ch in "\\|[]`*_<>":
        s = s.replace(ch, "\\" + ch)
    return s


def link(url):
    return url.replace(" ", "%20").replace("(", "%28").replace(")", "%29")


def fmt_loc(locs):
    if not locs:
        return ""
    first = locs[0].removesuffix(", United States").removesuffix(", USA")
    return esc(first) + (f" +{len(locs) - 1}" if len(locs) > 1 else "")


def fmt_time(iso):
    return datetime.fromisoformat(iso).strftime("%-I:%M %p")


def fmt_added(j):
    """Non-breaking space keeps "2:07 PM" on one line so the column never gets squeezed."""
    if j.get("added_precision", "time") != "time":
        return "-"
    return fmt_time(j["first_seen"]).replace(" ", "&nbsp;")


def issue_link(site_repo, action, j):
    """Prefilled 'new issue' URL; submitting it marks (or unmarks) the job."""
    title = f"{action}: {j['id']} | {j['company']} - {j['title']}"[:200]
    body = ("Submit this issue to update your applied list. Job Radar records it and closes the issue "
            "within a few minutes. Only issues opened by the repo owner are processed.")
    q = urllib.parse.urlencode({"title": title, "body": body}, quote_via=urllib.parse.quote)
    return f"https://github.com/{site_repo}/issues/new?{q}"


def openings(jobs):
    """Same type, company, title and cities: one row. Each opening has its own company job id, so its own link."""
    groups = {}
    for j in jobs:
        same = groups.setdefault((j["type"], j["fuzzy_key"], frozenset(cities(j["locations"])), frozenset(map(region, j["locations"]))), [])
        group = next((g for g in same if all(same_term(j["title"], o["title"]) for o in g)), None)
        if group is None:
            same.append([j])
        else:
            group.append(j)
    return [g for same in groups.values() for g in same]


def row_md(group, applied=None, site_repo=None):
    j, n = group[0], len(group)
    links = " ".join(f"[{'Apply' if i == 1 else i}]({link(o['apply_url'])})" for i, o in enumerate(group, 1))
    line = (f"| {esc(j['company'])} | {esc(j['title'])}{f' ({n} openings)' if n > 1 else ''} | {fmt_loc(j['locations'])} | "
            f"{fmt_added(j)} | {links} |")
    if site_repo:
        line += " " + " ".join(f"[✅]({issue_link(site_repo, 'unapply', o)})" if o["id"] in (applied or {})
                               else f"[☐]({issue_link(site_repo, 'applied', o)})" for o in group) + " |"
    return line


def sort_key(j):
    return (-datetime.fromisoformat(j["first_seen"]).timestamp(), j["company"].casefold(), j["id"])


def page_name(day, part):
    return f"{day}.md" if part == 1 else f"{day}-part{part}.md"


def day_pages(day, jobs, prev_day=None, applied=None, site_repo=None):
    """Returns [(filename, text)]. Split into parts of MAX_ROWS rows."""
    by_type = {t: sorted((j for j in jobs if j["type"] == t), key=sort_key) for t, _ in SECTIONS}
    flat = [(t, g) for t, _ in SECTIONS for g in openings(by_type[t])]
    chunks = [flat[i:i + MAX_ROWS] for i in range(0, len(flat), MAX_ROWS)] or [[]]
    n_parts = len(chunks)
    is_backlog = day == "backlog"
    title = "Backlog: jobs already listed when Job Radar started" if is_backlog else \
        f"Jobs: {date.fromisoformat(day).strftime('%a')}, {day}"
    latest = max((j["first_seen"] for j in jobs), default=None)
    counts = " | ".join(f"{label} {len(by_type[t])}" for t, label in SECTIONS)

    pages = []
    for p, chunk in enumerate(chunks, 1):
        lines = [f"# {title}" + (f" (part {p} of {n_parts})" if n_parts > 1 else ""), ""]
        summary = f"**{len(jobs)} {'jobs' if is_backlog else 'new'}** | {counts}"
        if latest and not is_backlog:
            summary += f" | Latest added {fmt_time(latest)} ET"
        if site_repo:
            summary += f" | Applied {sum(1 for j in jobs if j['id'] in (applied or {}))}"
        lines += [summary, ""]
        nav = ["[Index](../README.md)"]
        if prev_day:
            nav.append(f"[Previous day]({prev_day}.md)")
        if n_parts > 1:
            nav += [f"[Part {q}]({page_name(day, q)})" for q in range(1, n_parts + 1) if q != p]
        lines += [" | ".join(nav), ""]
        for t, label in SECTIONS:
            rows = [g for tt, g in chunk if tt == t]
            if rows:
                lines += ["<details open>", f"<summary><h2>{label} ({len(by_type[t])})</h2></summary>", "",
                          HEADER_APPLIED if site_repo else HEADER,
                          *(row_md(g, applied, site_repo) for g in rows), "", "</details>", ""]
        if not chunk:
            lines += ["No new jobs yet today.", ""]
        if not is_backlog:
            lines += ["_Added = when Job Radar first saw the job in a source repo (ET), not the company's posting time._", ""]
        if site_repo:
            lines += ["_Applied: click ☐, then Submit on the issue that opens. The row shows ✅ within a few minutes. "
                      "Click ✅ to undo._", ""]
        pages.append((page_name(day, p), "\n".join(lines)))
    return pages


def page_check(day, jobs, pages):
    """H2: one row per group of openings, and every job's apply link is present."""
    text = "\n".join(t for _, t in pages)
    rows = [l for l in text.splitlines() if l.startswith("| ") and not l.startswith("| Company |")]
    problems = []
    expected = len(openings(jobs))
    if len(rows) != expected:
        problems.append(f"{day}: {len(rows)} rows rendered, expected {expected}")
    for j in jobs:
        if f"]({link(j['apply_url'])})" not in text:
            problems.append(f"{day}: missing {j['company']} / {j['title']} ({j['id']})")
    if problems:
        raise PageCheckError("page check failed:\n  " + "\n  ".join(problems[:20]))


def index_md(days, applied=None, site_repo=None):
    """days: {day: jobs}; backlog excluded from the table."""
    applied = applied or {}
    lines = ["# Job Radar", "",
             "New internship and new-grad tech postings, collected every 15 minutes from 8 community "
             "job-board repos. One page per day (US Eastern time); each job appears once, on the day it was first seen. "
             "Only tech roles in the USA are shown; the rest are in [jobs/hidden.csv](jobs/hidden.csv).",
             ""]
    if site_repo:
        lines += [f"**Applied: {len(applied)}**", ""]
    lines += ["| Date | New | Internships | Full-time |" + (" Applied |" if site_repo else ""),
              "|---|---|---|---|" + ("---|" if site_repo else "")]
    for d in sorted((d for d in days if d != "backlog"), reverse=True):
        js = days[d]
        n = {t: sum(j["type"] == t for j in js) for t, _ in SECTIONS}
        lines.append(f"| [{d}](jobs/{d}.md) | {len(js)} | {n['internship']} | {n['full_time']} |"
                     + (f" {sum(1 for j in js if j['id'] in applied)} |" if site_repo else ""))
    if "backlog" in days:
        lines += ["", f"{len(days['backlog']):,} listings posted before the start date are tracked (so they never show up as new) but not listed."]
    lines += ["", "Pages before the first run's time were backfilled from each source's posted date; "
              "Added shows `-` where the source gives only a date.", "", "Sources: SimplifyJobs (Summer2027-Internships, New-Grad-Positions), vanshb03 (Summer2027-Internships, "
              "New-Grad-2027), speedyapply (2027-SWE-College-Jobs, 2027-AI-College-Jobs), jobright-ai "
              "(2026-Software-Engineer-Internship, 2026-Software-Engineer-New-Grad).",
              "", "Plan and checklist: [docs/](docs/PLAN.md)", ""]
    return "\n".join(lines)


SITE_FIELDS = ("id", "company", "title", "locations", "type", "apply_url")


def site_json(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"


def site_day(jobs):
    """Compact rows for the website (PLAN 9c). added: ISO time, or just the date when only the date is known."""
    return [{**{k: j[k] for k in SITE_FIELDS},
             "added": j["first_seen"] if j.get("added_precision", "time") == "time" else j["first_seen"][:10]}
            for j in sorted(jobs, key=sort_key)]


def site_index(by_day):
    return {"days": [{"day": d, "new": len(js), **{t: sum(j["type"] == t for j in js) for t, _ in SECTIONS}}
                     for d, js in sorted(by_day.items(), reverse=True) if d != "backlog"]}


def hidden_csv(hidden):
    """Log of every job kept off the pages, so a wrong filter decision can be found. hidden: [(job, reason)]"""
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["Day", "Reason", "Company", "Title", "Location", "Link", "Id"])
    for j, reason in sorted(hidden, key=lambda x: (x[0]["day"], x[0]["id"]), reverse=True):
        w.writerow([j["day"], reason, j["company"], j["title"], "; ".join(j["locations"]), j["apply_url"], j["id"]])
    return out.getvalue()


def write_if_changed(path, text):
    path = Path(path)
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    atomic_write(path, text)
    return True


def render(state, root, days=None, site_repo=None):
    """Render the given days (default: all) plus the index. Returns list of written paths."""
    root = Path(root)
    ap = root / "data" / "applied.json"
    applied = json.loads(ap.read_text()) if ap.exists() else {}
    by_day, hidden = {}, []
    for j in state.jobs.values():
        day_jobs = by_day.setdefault(j["day"], [])
        reason = "" if j["day"] == "backlog" or j["id"] in applied else hidden_reason(j)
        if reason:
            hidden.append((j, reason))
        else:
            day_jobs.append(j)
    shown = [d for d in by_day if d != "backlog"]   # pre-start-date listings: tracked, not rendered
    targets = sorted(shown) if days is None else sorted(d for d in days if d in shown)
    dated = sorted(d for d in by_day if d != "backlog")
    written = []
    for day in targets:
        prev = None if day == "backlog" else next((d for d in reversed(dated) if d < day), None)
        pages = day_pages(day, by_day[day], prev, applied, site_repo)
        page_check(day, by_day[day], pages)
        if write_if_changed(root / "site-data" / "days" / f"{day}.json", site_json(site_day(by_day[day]))):
            written.append(root / "site-data" / "days" / f"{day}.json")
        stale = sorted(root.glob(f"jobs/{day}-part*.md"))
        for name, text in pages:
            if write_if_changed(root / "jobs" / name, text):
                written.append(root / "jobs" / name)
        names = {n for n, _ in pages}
        for p in stale:
            if p.name not in names:
                p.unlink()
                written.append(p)
    if write_if_changed(root / "jobs" / "hidden.csv", hidden_csv(hidden)):
        written.append(root / "jobs" / "hidden.csv")
    if write_if_changed(root / "site-data" / "index.json", site_json(site_index(by_day))):
        written.append(root / "site-data" / "index.json")
    if write_if_changed(root / "README.md", index_md(by_day, applied, site_repo)):
        written.append(root / "README.md")
    return written

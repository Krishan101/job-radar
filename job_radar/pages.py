"""The Markdown pages: one per day, and the README with the list of days."""
from datetime import date, datetime

from . import chart
from .labels import openings, places

MAX_ROWS = 1000          # a longer day is split into parts: GitHub stops showing very large files
SITE = "https://krishan101.github.io/job-tracker/"
SECTIONS = [("internship", "Internships"), ("full_time", "Full-time")]
HEADER = "| Company | Role | Location | Added | Apply |\n|---|---|---|---|---|"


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
    if j["added_precision"] != "time":
        return "-"
    return fmt_time(j["first_seen"]).replace(" ", "&nbsp;")


def row_md(group):
    j, n = group[0], len(group)
    links = " ".join(f"[{'Apply' if i == 1 else i}]({link(o['apply_url'])})" for i, o in enumerate(group, 1))
    return (f"| {esc(j['company'])} | {esc(j['title'])}{f' ({n} openings)' if n > 1 else ''} | {fmt_loc(places(j))} | "
            f"{fmt_added(j)} | {links} |")


def sort_key(j):
    return (-datetime.fromisoformat(j["first_seen"]).timestamp(), j["company"].casefold(), j["id"])


def page_name(day, part):
    return f"{day}.md" if part == 1 else f"{day}-part{part}.md"


def day_pages(day, jobs, prev_day=None):
    """Returns [(filename, text)]. Split into parts of MAX_ROWS rows."""
    by_type = {t: sorted((j for j in jobs if j["type"] == t), key=sort_key) for t, _ in SECTIONS}
    flat = [(t, g) for t, _ in SECTIONS for g in openings(by_type[t])]
    chunks = [flat[i:i + MAX_ROWS] for i in range(0, len(flat), MAX_ROWS)] or [[]]
    n_parts = len(chunks)
    title = f"Jobs: {date.fromisoformat(day).strftime('%a')}, {day}"
    latest = max((j["first_seen"] for j in jobs), default=None)
    counts = " | ".join(f"{label} {len(by_type[t])}" for t, label in SECTIONS)

    pages = []
    for p, chunk in enumerate(chunks, 1):
        lines = [f"# {title}" + (f" (part {p} of {n_parts})" if n_parts > 1 else ""), ""]
        summary = f"**{len(jobs)} new** | {counts}"
        if latest:
            summary += f" | Latest added {fmt_time(latest)} ET"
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
                          HEADER,
                          *(row_md(g) for g in rows), "", "</details>", ""]
        if not chunk:
            lines += ["No new jobs yet today.", ""]
        lines += ["_Added = when Job Radar first saw the job in a source repo (ET), not the company's posting time._", ""]
        pages.append((page_name(day, p), "\n".join(lines)))
    return pages


def page_check(day, jobs, pages):
    """Every page is complete: one row per group of openings, and every job's apply link is present."""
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


def day_table(days, by_day, year=False):
    lines = ["| Date | New | Internships | Full-time |", "|---|---|---|---|"]
    for day in days:
        d, jobs = date.fromisoformat(day), by_day[day]
        n = {t: sum(j["type"] == t for j in jobs) for t, _ in SECTIONS}
        lines.append(f"| [{d:%a, %b} {d.day}{f', {d.year}' if year else ''}](jobs/{day}.md) | {len(jobs)} | {n['internship']} | {n['full_time']} |")
    return lines


def readme(by_day, older):
    """by_day: {day: shown jobs}; older: number of listings from before the start date."""
    order = sorted(by_day, reverse=True)
    week, month = (chart.full_days(by_day, n) for n in (7, chart.DAYS))
    lines = ["# Job Radar", "", "New tech internships and new-grad jobs in the USA, collected every 15 minutes from 8 job boards on GitHub. Every job is listed once.", ""]
    if week:
        n = {t: sum(counts[t] for _, counts in week) for t, _ in SECTIONS}
        lines += [f"**Last {len(week)} full days:** {sum(n.values()):,} new jobs, {n['internship']:,} internships and {n['full_time']:,} full-time", ""]
    lines += [(f"**[Newest jobs](jobs/{order[0]}.md)** | " if order else "") + f"**[Website and application tracker]({SITE})** | [How it works](docs/PLAN.md)", "",
              "## New jobs per day", ""]
    if len(month) > 1:
        alt = f"Line graph of new internships and full-time jobs per day, {month[0][0]:%b} {month[0][0].day} to {month[-1][0]:%b} {month[-1][0].day}. The numbers are in the table."
        lines += [f'<a href="{SITE}"><picture><source media="(prefers-color-scheme: dark)" srcset="jobs/chart-dark.svg"><img src="jobs/chart-light.svg" width="100%" alt="{alt}"></picture></a>', ""]
    lines += day_table(order[:7], by_day)
    if order[7:]:
        lines += ["", "<details>", "<summary>Older days</summary>", "", *day_table(order[7:], by_day, year=True), "", "</details>"]
    lines += ["", f"{older:,} listings from before the first day are stored, so they never show up as new, but not listed.", "",
              "## Good to know", "",
              "- Only tech roles in the USA are shown. Everything left out, with the reason, is in [jobs/hidden.csv](jobs/hidden.csv).",
              "- The apply link goes to the company whenever one is known, otherwise to Jobright.",
              "- Added is when Job Radar first saw the job. It shows `-` where the source gives only a date.",
              "- [AUDIT.md](AUDIT.md) is the daily check that no listing was missed.", "",
              "## Sources", "",
              "| Board | Repos |", "|---|---|",
              "| SimplifyJobs | [Summer2027-Internships](https://github.com/SimplifyJobs/Summer2027-Internships), [New-Grad-Positions](https://github.com/SimplifyJobs/New-Grad-Positions) |",
              "| vanshb03 | [Summer2027-Internships](https://github.com/vanshb03/Summer2027-Internships), [New-Grad-2027](https://github.com/vanshb03/New-Grad-2027) |",
              "| speedyapply | [2027-SWE-College-Jobs](https://github.com/speedyapply/2027-SWE-College-Jobs), [2027-AI-College-Jobs](https://github.com/speedyapply/2027-AI-College-Jobs) |",
              "| Jobright | [2026-Software-Engineer-Internship](https://github.com/jobright-ai/2026-Software-Engineer-Internship), [2026-Software-Engineer-New-Grad](https://github.com/jobright-ai/2026-Software-Engineer-New-Grad) |", "",
              "## Folders", "",
              "| Folder | What is in it |", "|---|---|",
              "| `jobs/` | A page per day, and the hidden jobs |",
              "| `data/` | Every job ever seen. Everything else is made from it |",
              "| `site-data/` | The same jobs for the website |",
              "| `job_radar/` | The code |",
              "| `tests/`, `scripts/`, `docs/` | Tests, the daily check of the sources, and the plan, checklist, log and test list |", "",
              "_This page is written by the code (`job_radar/pages.py`). Changes made here by hand are overwritten._", ""]
    return "\n".join(lines)

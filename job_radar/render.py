"""Writes everything that is made from the stored jobs: day pages, README and its graph, hidden jobs and the website's files."""
import csv
import io
from pathlib import Path

from . import chart, feed, pages
from .relevance import hidden_reason
from .state import atomic_write


def hidden_csv(hidden):
    """Every job kept off the pages, so a wrong filter decision can be found. hidden: [(job, reason)]"""
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["Day", "Reason", "Company", "Title", "Location", "Link", "Id"])
    for j, reason in sorted(hidden, key=lambda x: (x[0]["day"], x[0]["id"]), reverse=True):
        w.writerow([j["day"], reason, j["company"], j["title"], "; ".join(j["locations"]), j["apply_url"], j["id"]])
    return out.getvalue()


def split(jobs):
    """Every stored job is in exactly one place: ({day: shown jobs}, [(hidden job, reason)], number from before the start date)."""
    by_day, hidden, older = {}, [], 0
    for j in jobs:
        if j["day"] == "backlog":
            older += 1
            continue
        shown = by_day.setdefault(j["day"], [])       # a day with only hidden jobs still gets its page
        reason = hidden_reason(j)
        if reason:
            hidden.append((j, reason))
        else:
            shown.append(j)
    return by_day, hidden, older


def render(state, root, days=None):
    """Write the given days (default: all) and the files about all days. Returns the paths that changed."""
    root, written = Path(root), []
    by_day, hidden, older = split(state.jobs.values())

    def write(path, text):
        path = root / path
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            atomic_write(path, text)
            written.append(path)

    order = sorted(by_day)
    for day in order if days is None else sorted(set(days) & set(order)):
        previous = order[order.index(day) - 1] if day != order[0] else None
        parts = pages.day_pages(day, by_day[day], previous)
        pages.page_check(day, by_day[day], parts)
        write(f"site-data/days/{day}.json", feed.compact(feed.day_rows(by_day[day])))
        for name, text in parts:
            write(f"jobs/{name}", text)
        for old in set(root.glob(f"jobs/{day}-part*.md")) - {root / "jobs" / name for name, _ in parts}:
            old.unlink()
            written.append(old)
    write("jobs/hidden.csv", hidden_csv(hidden))
    write("site-data/index.json", feed.compact(feed.index(by_day)))
    for theme in chart.THEMES:
        graph = chart.svg(chart.full_days(by_day, chart.DAYS), theme)
        if graph:
            write(f"jobs/chart-{theme}.svg", graph)
    write("README.md", pages.readme(by_day, older))
    return written

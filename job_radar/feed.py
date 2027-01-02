"""The files the website reads: site-data/index.json and site-data/days/<day>.json."""
import json

from .labels import is_hardware, openings, places, seasons
from .pages import SECTIONS, sort_key


def compact(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"


def day_rows(jobs):
    """One row per job, newest first. Optional keys are left out when there is nothing to say:
    terms (season as the source writes it), seasons (spring, summer, fall), area ("hardware"), same (id of the first
    opening, for openings that share a row)."""
    first = {j["id"]: g[0]["id"] for g in openings(sorted(jobs, key=sort_key)) if len(g) > 1 for j in g}
    rows = []
    for j in sorted(jobs, key=sort_key):
        extra = {"terms": j["extra"].get("terms"), "seasons": seasons(j), "area": "hardware" if is_hardware(j) else None, "same": first.get(j["id"])}
        rows.append({**{k: j[k] for k in ("id", "company", "title", "type", "apply_url")}, "locations": places(j),
                     "added": j["first_seen"] if j["added_precision"] == "time" else j["first_seen"][:10],
                     **{k: v for k, v in extra.items() if v}})
    return rows


def index(by_day):
    return {"days": [{"day": day, "new": len(jobs), **{t: sum(j["type"] == t for j in jobs) for t, _ in SECTIONS}}
                     for day, jobs in sorted(by_day.items(), reverse=True)]}

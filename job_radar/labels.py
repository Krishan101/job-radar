"""What the website and the pages say about a job besides its own fields. Decided here once, so both always agree."""
import re

from .normalize import cities, region, same_term
from .relevance import abroad

HARDWARE = re.compile(r"hardware|\basics?\b|fpga|\brtl\b|vlsi|silicon(?! valley)|circuit|embedded|firmware|electrical|electronics?\b|analog\b|semiconductor"
                      r"|(?:design|formal) verification|\bsoc\b|\bpcb\b|signal (?:integrity|processing)|mechanical|mechatronic|physical design|photonic|\brf\b", re.I)
SEASONS = {"spring": re.compile(r"winter|spring|january", re.I), "summer": re.compile(r"summer", re.I), "fall": re.compile(r"\bfall\b|autumn", re.I)}


def is_hardware(job):
    return bool(HARDWARE.search(job["title"]))


def seasons(job):
    """Seasons named by the source or the title. Winter counts as spring: both start in January."""
    text = " ".join([*job["extra"].get("terms", []), job["title"]])
    return [name for name, rule in SEASONS.items() if rule.search(text)]


def places(job):
    """Locations, those in the USA first."""
    return sorted(job["locations"], key=abroad)


def openings(jobs):
    """Same type, company, title and cities: one row. Each opening has its own company job id, so its own link."""
    groups = {}
    for j in jobs:
        key = (j["type"], j["fuzzy_key"], frozenset(cities(j["locations"])), frozenset(map(region, j["locations"])))
        same = groups.setdefault(key, [])
        group = next((g for g in same if all(same_term(j["title"], o["title"]) for o in g)), None)
        if group is None:
            same.append([j])
        else:
            group.append(j)
    return [g for same in groups.values() for g in same]

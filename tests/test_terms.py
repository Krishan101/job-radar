"""Season of a job (terms): read from the source, kept on the job, passed to the website."""
import json

import pytest

from job_radar.adapters.simplify_json import parse, seasons
from job_radar.render import site_day
from job_radar.state import State
from tests.test_job_id import ing, row
from tests.test_render import job


@pytest.mark.parametrize("entry,want", [
    ({"terms": ["Summer 2027", "Fall 2027"]}, ["Summer 2027", "Fall 2027"]), ({"terms": ["N/A"]}, []), ({"terms": []}, []),
    ({"terms": None, "season": "Spring/Summer"}, ["Spring/Summer"]), ({"season": "null"}, []), ({"season": None}, []), ({}, []),
    ({"terms": "Summer 2027"}, []), ({"terms": [None, 5, " Winter 2027 "]}, ["Winter 2027"]), ({"terms": ["<b>x</b>"]}, [])])
def test_seasons(entry, want):
    assert seasons(entry) == want


def test_strange_terms_never_drop_a_listing():
    base = {"active": True, "company_name": "A", "title": "T", "locations": [], "url": "https://x.com/1", "id": "1"}
    body = json.dumps([{**base, "terms": t} for t in (None, 5, {}, "x", [[]], ["Summer 2027"])])
    warnings = []
    rows = parse({"id": "s", "repo": "O/r"}, "f", "internship", body, warnings)
    assert len(rows) == 6 and not warnings and [r.extra.get("terms") for r in rows] == [None] * 5 + [["Summer 2027"]]


def test_job_keeps_the_most_exact_season(tmp_path):
    i = ing(State(tmp_path))
    def add(source, terms):
        r = row(source, url="https://x.com/jobs/12345")
        r.extra = {"terms": terms} if terms else {}
        return i.ingest(r)
    _, jid = add("speedy-swe", None)
    terms = lambda: i.st.jobs[jid]["extra"].get("terms")
    for source, given, want in (("vansh-intern", ["Summer"], ["Summer"]), ("simplify-intern", ["Summer 2027"], ["Summer 2027"]),
                                ("vansh-intern", ["Fall"], ["Summer 2027"]), ("speedy-swe", None, ["Summer 2027"])):
        assert add(source, given) == ("merged", jid) and terms() == want
    i.changed_days.clear()
    add("simplify-intern", ["Summer 2027"])
    assert not i.changed_days                          # nothing new: no page is rewritten


def test_website_gets_the_season_only_when_known():
    a, b = job(1), {**job(2), "extra": {"terms": ["Summer 2027"]}}
    got = {r["id"]: r.get("terms", "absent") for r in site_day([a, b])}
    assert got == {a["id"]: "absent", b["id"]: ["Summer 2027"]}

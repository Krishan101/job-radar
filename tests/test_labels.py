"""What the website is told about a job: area, seasons, US place first, shared rows."""
import pytest

from job_radar.feed import day_rows
from job_radar.labels import is_hardware, openings, places, seasons
from job_radar.pages import day_pages
from tests.test_render import job


@pytest.mark.parametrize("title,want", [
    ("FPGA Engineer", True), ("ASIC Design Intern", True), ("Embedded Software Engineer", True), ("Hardware Verification Intern", True),
    ("Software Engineer, Silicon Valley", False), ("Basic Research Intern", False), ("Society Data Analyst", False), ("Software Engineer Intern", False)])
def test_hardware(title, want):
    assert is_hardware(job(1, title=title)) is want


@pytest.mark.parametrize("title,terms,want", [
    ("SWE Intern", ["Winter 2027"], ["spring"]), ("SWE Intern Summer 2027", [], ["summer"]), ("SWE Intern", ["Spring/Summer"], ["spring", "summer"]),
    ("SWE Intern Fall", ["Fall 2027"], ["fall"]), ("Waterfall Analyst", [], []), ("SWE Intern", [], [])])
def test_seasons(title, terms, want):
    assert seasons({**job(1, title=title), "extra": {"terms": terms}}) == want


def test_us_place_first_and_no_place_lost():
    locs = ["London, UK", "Austin, TX", "Toronto, ON, Canada", "Boston, MA"]
    got = places(job(1, locs=locs))
    assert got == ["Austin, TX", "Boston, MA", "London, UK", "Toronto, ON, Canada"] and places(job(1, locs=[])) == []


def test_website_shares_rows_exactly_like_the_page():
    jobs = [dict(job(i, t=f"1{i}:00"), fuzzy_key="acme|swe") for i in (1, 2, 3)] + [dict(job(4, locs=["Boston, MA"]), fuzzy_key="acme|swe")]
    rows = day_rows(jobs)
    assert {r["id"]: r.get("same") for r in rows} == {"j_1": "j_3", "j_2": "j_3", "j_3": "j_3", "j_4": None}
    (_, page), = day_pages("2026-12-09", jobs)
    assert page.count("\n| Acme") == len({r.get("same", r["id"]) for r in rows}) == len(openings(jobs)) == 2

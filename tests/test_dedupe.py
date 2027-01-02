"""TESTS.md D1-D14. Rows are fed straight into the Ingestor; no network."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from job_radar.adapters import Row
from job_radar.pipeline import Ingestor
from job_radar.state import State

ET = ZoneInfo("America/New_York")
CFG = {"exclude_title_keywords": []}
T0 = datetime(2026, 12, 9, 10, 0, tzinfo=ET)


def row(source="simplify-intern", company="Acme", title="Software Engineering Intern", loc="Austin, TX",
        url="https://jobs.lever.co/acme/1", native=None, type_="internship", short=False):
    return Row(source=source, type=type_, company=company, title=title, locations=[loc] if loc else [],
               url=url, native_key=native, short_link=short)


def ing(state, now=T0, resolver=lambda u: None):
    return Ingestor(state, CFG, now, seed=False, resolver=resolver)


def jr(title="Software Engineering Intern", loc="Austin, TX, United States", jid="a" * 24):
    return row("jobright-swe-intern", title=title, loc=loc, url=f"https://jobright.ai/jobs/info/{jid}?utm_source=x",
               native=f"jobright:{jid}")


def test_d1_same_native_key_twice(tmp_path):
    st = State(tmp_path)
    assert ing(st).ingest(row(native="simplifyjobs:u1"))[0] == "new"
    out, jid = ing(st, T0 + timedelta(days=1)).ingest(row(native="simplifyjobs:u1"))
    assert out == "merged" and len(st.jobs) == 1 and st.jobs[jid]["last_seen_day"] == "2026-12-10"


def test_d2_tracking_params_merge_across_sources(tmp_path):
    st, i = State(tmp_path), None
    i = ing(st)
    i.ingest(row(url="https://x.com/careers?gh_jid=5", native="simplifyjobs:u1"))
    out, jid = i.ingest(row("speedy-swe", title="SWE Intern - Platform", url="https://www.x.com/careers/?gh_jid=5&gh_src=z"))
    assert out == "merged" and st.jobs[jid]["sources"] == ["simplify-intern", "speedy-swe"]


def test_d3_amazon_two_reqs_stay_separate(tmp_path):  # real case
    st, i = State(tmp_path), ing(State(tmp_path))
    i = ing(st)
    a = i.ingest(row("speedy-swe", "Amazon", url="https://www.amazon.jobs/jobs/10621266/apply", loc="San Francisco, CA"))
    b = i.ingest(row("speedy-swe", "Amazon", url="https://www.amazon.jobs/jobs/10621265/apply", loc="San Francisco, CA"))
    assert a[0] == b[0] == "new" and len(st.jobs) == 2


def test_d4_jobright_merges_into_simplify_and_keeps_direct_link(tmp_path):
    st = State(tmp_path)
    i = ing(st)
    i.ingest(row(native="simplifyjobs:u1"))
    out, jid = i.ingest(jr())
    assert out == "merged" and st.jobs[jid]["apply_url"] == "https://jobs.lever.co/acme/1"


def test_d5_different_cities_stay_separate(tmp_path):
    st = State(tmp_path)
    i = ing(st)
    i.ingest(row(native="simplifyjobs:u1", loc="Austin, TX"))
    assert i.ingest(jr(loc="Seattle, WA, United States"))[0] == "new"


def test_d6_d7_title_window(tmp_path):
    st = State(tmp_path)
    ing(st).ingest(row(native="simplifyjobs:u1"))
    assert ing(st, T0 + timedelta(days=5)).ingest(jr(jid="b" * 24))[0] == "merged"
    # last seen on day 5; a repost within 30 days is a repeat, later it is news again
    assert ing(st, T0 + timedelta(days=35)).ingest(jr(jid="d" * 24))[0] == "merged"
    assert ing(st, T0 + timedelta(days=66)).ingest(jr(jid="c" * 24))[0] == "new"


def test_d8_job_stays_on_first_day(tmp_path):
    st = State(tmp_path)
    _, jid = ing(st).ingest(row(native="simplifyjobs:u1"))
    i2 = ing(st, T0 + timedelta(days=1))
    i2.ingest(row(native="simplifyjobs:u1"))
    assert st.jobs[jid]["day"] == "2026-12-09" and i2.new_ids == [] and "2026-12-10" not in i2.changed_days


def test_d9_url_match_is_permanent(tmp_path):
    st = State(tmp_path)
    ing(st).ingest(row("speedy-swe"))
    assert ing(st, T0 + timedelta(days=30)).ingest(row("speedy-ai", title="Different wording"))[0] == "merged"


def test_d10_resolved_short_link_merges(tmp_path):
    st = State(tmp_path)
    ing(st).ingest(row(url="https://jobs.lever.co/acme/1", native="simplifyjobs:u1"))
    i = ing(st, resolver=lambda u: "https://jobs.lever.co/acme/1?utm_source=vansh")
    out, jid = i.ingest(row("vansh-intern", title="Totally different", url="https://go.vansh.nyc/1VF",
                            native="vanshb03:v1", short=True))
    assert out == "merged" and "vanshb03:v1" in st.jobs[jid]["native_keys"]


def test_d11_unresolved_short_link_uses_fuzzy(tmp_path):
    st = State(tmp_path)
    ing(st).ingest(row(native="simplifyjobs:u1"))
    out, _ = ing(st).ingest(row("vansh-intern", url="https://go.vansh.nyc/1VF", native="vanshb03:v1", short=True))
    assert out == "merged"


def test_d12_same_new_job_twice_in_one_run(tmp_path):
    st = State(tmp_path)
    i = ing(st)
    i.ingest(row("speedy-swe"))
    i.ingest(row("speedy-ai"))
    assert len(st.jobs) == 1 and len(i.new_ids) == 1


def test_d13_better_url_upgrades_apply_url_keeps_id(tmp_path):
    st = State(tmp_path)
    _, jid = ing(st).ingest(jr())
    assert st.jobs[jid]["apply_url"].startswith("https://jobright.ai/")
    _, jid2 = ing(st).ingest(row(native="simplifyjobs:u1"))
    assert jid2 == jid and st.jobs[jid]["apply_url"] == "https://jobs.lever.co/acme/1"


def test_d14_type_conflict_keeps_first(tmp_path):
    st = State(tmp_path)
    i = ing(st)
    _, jid = i.ingest(row(native="simplifyjobs:u1"))
    i.ingest(row("speedy-swe", type_="full_time"))
    assert st.jobs[jid]["type"] == "internship" and "type conflict" in i.warnings[0]


def test_jobright_copy_joins_one_of_several_openings(tmp_path):
    st2 = State(tmp_path)
    i2 = ing(st2)
    i2.ingest(row("simplify-newgrad", "Microsoft", "Software Engineer", "Redmond, WA", "https://careers.microsoft.com/1"))
    i2.ingest(row("simplify-newgrad", "Microsoft", "Software Engineer", "Redmond, WA", "https://careers.microsoft.com/2"))
    out = i2.ingest(row("jobright-swe-newgrad", "Microsoft", "Software Engineer", "Redmond, WA, United States",
                        "https://jobright.ai/jobs/info/" + "e" * 24, native="jobright:" + "e" * 24))
    assert out[0] == "merged" and len(st2.jobs) == 2


def test_seed_day_is_backlog(tmp_path):
    st = State(tmp_path)
    i = Ingestor(st, CFG, T0, seed=True, resolver=lambda u: 1 / 0)  # seed never resolves
    _, jid = i.ingest(row("vansh-intern", url="https://go.vansh.nyc/1VF", native="vanshb03:v1", short=True))
    assert st.jobs[jid]["day"] == "backlog"


# First run placement (start_date): posted dates from each source
from datetime import date as _date
from job_radar.pipeline import posted

NOW = datetime(2026, 12, 9, 5, 30, tzinfo=ET)


def test_posted_parsing():
    epoch = int(datetime(2026, 12, 8, 14, 7, tzinfo=ET).timestamp())
    d, exact = posted(Row("s", "internship", "c", "t", [], "u", extra={"posted_epoch": epoch}), NOW)
    assert d == _date(2026, 12, 8) and exact.hour == 14
    assert posted(Row("s", "internship", "c", "t", [], "u", extra={"age": "1d", "age_base": "2026-12-08"}), NOW) == (_date(2026, 12, 7), None)
    assert posted(Row("s", "internship", "c", "t", [], "u", extra={"age": "1d", "age_base": None}), NOW) == (None, None)
    assert posted(Row("s", "internship", "c", "t", [], "u", extra={"posted_raw": "Dec 08"}), NOW) == (_date(2026, 12, 8), None)
    jan = datetime(2027, 1, 2, tzinfo=ET)
    assert posted(Row("s", "internship", "c", "t", [], "u", extra={"posted_raw": "Dec 31"}), jan)[0] == _date(2026, 12, 31)
    assert posted(Row("s", "internship", "c", "t", [], "u", extra={"posted_raw": "Today"}), NOW) == (None, None)


def seed_ing(st):
    return Ingestor(st, dict(CFG, start_date=_date(2026, 12, 8)), NOW, seed=True, resolver=lambda u: None)


def test_seed_places_jobs_by_posted_date(tmp_path):
    st = State(tmp_path)
    i = seed_ing(st)
    ep = lambda *a: int(datetime(*a, tzinfo=ET).timestamp())
    _, a = i.ingest(Row("simplify-intern", "internship", "A", "SWE Intern", [], "https://a.com/1", "simplifyjobs:1",
                        extra={"posted_epoch": ep(2026, 12, 8, 14, 7)}))
    _, b = i.ingest(Row("simplify-intern", "internship", "B", "SWE Intern", [], "https://b.com/1", "simplifyjobs:2",
                        extra={"posted_epoch": ep(2026, 12, 7, 23, 0)}))
    _, c = i.ingest(Row("jobright-swe-intern", "internship", "C", "SWE Intern", [], "https://jobright.ai/jobs/info/" + "c" * 24,
                        "jobright:" + "c" * 24, extra={"posted_raw": "Dec 09"}))
    ja, jb, jc = st.jobs[a], st.jobs[b], st.jobs[c]
    assert (ja["day"], ja["added_precision"], ja["first_seen"]) == ("2026-12-08", "time", "2026-12-08T14:07:00-05:00")
    assert jb["day"] == "backlog"                                   # before start_date
    assert (jc["day"], jc["added_precision"]) == ("2026-12-09", "date")


def test_after_seed_placement_is_first_seen(tmp_path):
    st = State(tmp_path)
    i = Ingestor(st, dict(CFG, start_date=_date(2026, 12, 8)), NOW, seed=False, resolver=lambda u: None)
    _, a = i.ingest(Row("simplify-intern", "internship", "A", "SWE Intern", [], "https://a.com/1", "simplifyjobs:1",
                        extra={"posted_epoch": 1}))
    assert st.jobs[a]["day"] == "2026-12-09" and st.jobs[a]["first_seen"] == NOW.isoformat(timespec="seconds")


# Attempts to break the matching (v2 step 3)
import pytest
from job_radar import normalize as nz


@pytest.mark.parametrize("a,b", [("Data Engineer Intern - Spring 2027", "Data Engineer Intern - Summer 2027"), ("C++ Developer", "C# Developer"),
                                 ("SWE Intern - Summer 2026", "SWE Intern - Summer 2027"), ("Software Engineer I", "Software Engineer II")])
def test_lookalike_titles_stay_separate(tmp_path, a, b):
    st = State(tmp_path)
    i = ing(st)
    i.ingest(row(title=a, native="simplifyjobs:u1"))
    assert i.ingest(jr(title=b))[0] == "new"


def test_title_without_a_season_matches(tmp_path):
    i = ing(State(tmp_path))
    i.ingest(row(title="Software Engineer Intern - Summer 2027", native="simplifyjobs:u1"))
    assert i.ingest(jr(title="Software Engineer Intern"))[0] == "merged"


def test_same_city_name_in_another_state_stays_separate(tmp_path):
    i = ing(State(tmp_path))
    i.ingest(row(loc="Columbus, OH", native="simplifyjobs:u1"))
    assert i.ingest(jr(loc="Columbus, GA, United States"))[0] == "new"
    assert i.ingest(jr(loc="Columbus, Ohio, United States", jid="b" * 24))[0] == "merged"
    assert nz.same_place(["NYC"], ["New York, NY, United States"]) and nz.same_place(["SF"], ["San Francisco, CA"])


def test_jobright_side_by_side_is_two_openings_a_repost_is_not(tmp_path):
    st = State(tmp_path)
    i = ing(st)
    i.in_file = {"jobright:" + "a" * 24, "jobright:" + "b" * 24}
    assert i.ingest(jr(jid="a" * 24))[0] == i.ingest(jr(jid="b" * 24))[0] == "new"
    later = ing(st, T0 + timedelta(days=4))
    later.in_file = {"jobright:" + "c" * 24}          # the first two are gone from the list
    assert later.ingest(jr(jid="c" * 24))[0] == "merged"


def test_malformed_link_is_skipped_not_a_crash():
    from job_radar.adapters import is_http
    assert not is_http("http://[abc/jobs/1") and not is_http("") and is_http("https://x.com/jobs/1")

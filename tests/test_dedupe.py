"""TESTS.md D1-D14. Rows are fed straight into the Ingestor; no network."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from job_radar.adapters import Row
from job_radar.pipeline import Ingestor
from job_radar.state import State

ET = ZoneInfo("America/New_York")
CFG = {"fuzzy_window_days": 7, "exclude_title_keywords": []}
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


def test_d6_d7_fuzzy_window(tmp_path):
    st = State(tmp_path)
    ing(st).ingest(row(native="simplifyjobs:u1"))
    assert ing(st, T0 + timedelta(days=5)).ingest(jr(jid="b" * 24))[0] == "merged"
    # last_seen_day is now day 5; 8 days after that the fuzzy match expires
    assert ing(st, T0 + timedelta(days=13)).ingest(jr(jid="c" * 24))[0] == "new"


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


def test_ambiguous_fuzzy_match_is_new(tmp_path):
    st2 = State(tmp_path)
    i2 = ing(st2)
    i2.ingest(row("simplify-newgrad", "Microsoft", "Software Engineer", "Redmond, WA", "https://careers.microsoft.com/1"))
    i2.ingest(row("simplify-newgrad", "Microsoft", "Software Engineer", "Redmond, WA", "https://careers.microsoft.com/2"))
    out = i2.ingest(row("jobright-swe-newgrad", "Microsoft", "Software Engineer", "Redmond, WA, United States",
                        "https://jobright.ai/jobs/info/" + "e" * 24, native="jobright:" + "e" * 24))
    assert out[0] == "new" and len(st2.jobs) == 3


def test_seed_day_is_backlog(tmp_path):
    st = State(tmp_path)
    i = Ingestor(st, CFG, T0, seed=True, resolver=lambda u: 1 / 0)  # seed never resolves
    _, jid = i.ingest(row("vansh-intern", url="https://go.vansh.nyc/1VF", native="vanshb03:v1", short=True))
    assert st.jobs[jid]["day"] == "backlog"

"""TESTS.md K1-K17: job-system keys (PLAN 7a) and the one-time duplicate merge."""
import json
from datetime import timedelta

from job_radar.merge import merge_duplicates
from job_radar.normalize import ats_key
from job_radar.state import State
from tests.test_dedupe import T0, ing, row

WD = "https://intel.wd1.myworkdayjobs.com/{loc}External/job/US-Santa-Clara/Graduate-Intern_JR0279012"


def test_k1_workday_locale():
    keys = {ats_key(WD.format(loc=l), "Intel") for l in ("en-US/", "en-us/", "")}
    assert keys == {"workday:intel:jr0279012"}


def test_k2_workday_site_name_case():
    a = "https://trimble.wd1.myworkdayjobs.com/TrimbleCareers/job/Westminster-CO/Software-Intern_R52125"
    assert ats_key(a, "Trimble") == ats_key(a.replace("TrimbleCareers", "trimblecareers"), "Trimble") is not None


def test_k3_workday_site_vs_jobs_host():
    a = "https://wd3.myworkdaysite.com/recruiting/magna/Magna/job/Southfield-Michigan-US/Intern---Engineering-Software_R00260232"
    b = "https://magna.wd3.myworkdayjobs.com/en-US/Magna/job/Southfield-Michigan-US/Intern---Engineering-Software_R00260232"
    assert ats_key(a, "Magna") == ats_key(b, "Magna") == "workday:magna:r00260232"


def test_k4_workday_repost_suffix():
    a = "https://bah.wd1.myworkdayjobs.com/bah_jobs/job/Arlington-VA/AI-ML-Engineer_R8567"
    assert ats_key(a, "Booz") == ats_key(a + "-1", "Booz") == ats_key(a + "-1/apply", "Booz")
    # a REQ- prefix is part of the id, not a repost suffix
    assert ats_key("https://x.wd1.myworkdayjobs.com/s/job/C/T_REQ-4012", "X") == "workday:x:req-4012"


def test_k5_workday_different_reqs():  # real: Raytheon
    a = "https://globalhr.wd5.myworkdayjobs.com/rec_rtx_ext_gateway/job/US-IA/Software-Engineer-I_01874693"
    assert ats_key(a, "Raytheon") != ats_key(a.replace("01874693", "01879214"), "Raytheon")


def test_k6_icims_hosts_and_params():  # real: Peraton
    urls = ["https://careers-peraton.icims.com/jobs/182597/software-engineer/job",
            "https://peraton.jibeapply.com/jobs/182597?icims=1",
            "https://careers-peraton.icims.com/jobs/182597/job?mobile=true&needsRedirect=false"]
    assert {ats_key(u, "Peraton") for u in urls} == {"icims:peraton:182597"}


def test_k7_icims_company_domain():  # real: Keysight
    assert ats_key("https://jobs.keysight.com/jobs/58523?icims=1", "Keysight") == \
        ats_key("https://careers-keysight.icims.com/jobs/58523/job", "Keysight Inc.")


def test_k8_icims_same_number_different_companies():
    assert ats_key("https://careers-a.icims.com/jobs/100/job", "Acme") != \
        ats_key("https://careers-b.icims.com/jobs/100/job", "Globex")


def test_k9_greenhouse():
    keys = {ats_key(u, "Figma") for u in ("https://www.figma.com/careers/?gh_jid=123",
                                          "https://job-boards.greenhouse.io/figma/jobs/123",
                                          "https://boards.greenhouse.io/embed/job_app?token=123")}
    assert keys == {"greenhouse:123"}


def test_k10_lever_ashby():
    lv = "https://jobs.lever.co/palantir/b4aa51a2-bc43-4d67-bf55-12db7feefb3a"
    ab = "https://jobs.ashbyhq.com/notion/27090d0f-07d3-419b-adaa-837b5e22f947"
    assert ats_key(lv, "P") == ats_key(lv + "/apply", "P") == "lever:b4aa51a2-bc43-4d67-bf55-12db7feefb3a"
    assert ats_key(ab, "N") == ats_key(ab + "/application?embed=true", "N") == \
        "ashbyhq:27090d0f-07d3-419b-adaa-837b5e22f947"


def test_k11_amazon_has_no_key():
    assert ats_key("https://www.amazon.jobs/jobs/10622152", "Amazon") is None


def test_k12_unknown_system_no_key(tmp_path):
    assert ats_key("https://careers.example.com/job/123", "Example") is None
    st = State(tmp_path)
    i = ing(st)
    i.ingest(row(url="https://careers.example.com/job/1"))
    assert i.ingest(row(url="https://careers.example.com/job/2"))[0] == "new"   # D3 rule unchanged


def test_k13_ingest_workday_variant_merges(tmp_path):
    st = State(tmp_path)
    _, jid = ing(st).ingest(row(company="Intel", url=WD.format(loc="en-US/"), native="simplifyjobs:u1"))
    out, jid2 = ing(st, T0 + timedelta(hours=1)).ingest(
        row("speedy-swe", "Intel", title="Graduate Intern - Software", url=WD.format(loc="")))
    assert (out, jid2) == ("merged", jid) and len(st.jobs) == 1


def _store(tmp_path, specs):
    """specs: (day, hour, url). Builds a saved state with one job per spec, no job-system keys indexed."""
    st = State(tmp_path)
    for n, (day, hour, url) in enumerate(specs):
        first = f"{day}T{hour:02d}:00:00-05:00"
        st.add({"id": f"j_{n:012d}", "company": "Intel", "title": f"Intern {n}", "locations": ["Austin, TX"],
                "type": "internship", "apply_url": url, "urls": [url], "canonical_urls": [url],
                "native_keys": [f"n{n}"], "fuzzy_key": f"k{n}", "sources": [f"s{n}"], "extra": {},
                "first_seen": first, "added_precision": "time", "day": day, "last_seen_day": day})
    st.meta["files"] = {"f": {"job_ids": sorted(st.jobs)}}
    st.save()
    return State.load(tmp_path)


SPECS = [("2026-12-10", 9, WD.format(loc="en-us/")), ("2026-12-09", 14, WD.format(loc="en-US/")),
         ("2026-12-10", 8, WD.format(loc="")), ("2026-12-09", 15, "https://other.example.com/1")]


def test_k14_three_copies_two_days(tmp_path):
    st = _store(tmp_path, SPECS)
    merged = merge_duplicates(st, {})
    assert merged == [("j_000000000001", ["j_000000000002", "j_000000000000"])]
    keep = st.jobs["j_000000000001"]
    assert len(st.jobs) == 2 and keep["day"] == "2026-12-09" and keep["first_seen"].startswith("2026-12-09T14")
    assert sorted(keep["sources"]) == ["s0", "s1", "s2"] and len(keep["urls"]) == 3
    assert sorted(keep["native_keys"]) == ["n0", "n1", "n2"]
    assert "workday:intel:jr0279012" in keep["canonical_urls"] and keep["last_seen_day"] == "2026-12-10"


def test_k15_applied_mark_carried_over(tmp_path):
    st = _store(tmp_path, SPECS)
    applied = {"j_000000000000": {"at": "x", "issue": 9}}
    merge_duplicates(st, applied)
    assert applied == {"j_000000000001": {"at": "x", "issue": 9}}


def test_k16_merge_twice_changes_nothing(tmp_path):
    st = _store(tmp_path, SPECS)
    merge_duplicates(st, {})
    st.save()
    before = {p.name: p.read_text() for p in (tmp_path / "jobs").glob("*.json")}
    st2, applied = State.load(tmp_path), {}
    assert merge_duplicates(st2, applied) == [] and not st2.dirty_months and applied == {}
    st2.save()
    assert {p.name: p.read_text() for p in (tmp_path / "jobs").glob("*.json")} == before


def test_k17_meta_ids_remapped(tmp_path):
    st = _store(tmp_path, SPECS)
    merge_duplicates(st, {})
    st.save()
    meta = json.loads((tmp_path / "meta.json").read_text())
    assert meta["files"]["f"]["job_ids"] == ["j_000000000001", "j_000000000003"]

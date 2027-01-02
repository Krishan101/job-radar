"""Company job ids (v2 step 3). Links are real, taken from the stored jobs on 2027-01-01."""
import json

import pytest

from job_radar import dedupe as dd
from job_radar.state import State
from tests.test_dedupe import ing, row

SAME = [
    ("Apple", "https://jobs.apple.com/en-us/details/200698930", "https://jobs.apple.com/en-us/details/200698930-3956"),
    ("Amazon", "https://amazon.jobs/en/jobs/10622155/software-engineering-intern", "https://www.amazon.jobs/jobs/10622155/apply"),
    ("Honeywell", "https://ibqbjb.fa.ocs.oraclecloud.com/hcmUI/CandidateExperience/en/sites/Honeywell/job/156200",
     "https://ibqbjb.fa.ocs.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/job/156200"),
    ("Infleqtion", "https://apply.workable.com/coldquanta/j/588EF5FDD7/apply", "https://apply.workable.com/infleqtion/j/588EF5FDD7/"),
    ("AbbVie", "https://jobs.smartrecruiters.com/AbbVie/3743990017553036", "https://jobs.smartrecruiters.com/AbbVie/3743990017553036-2027-intern-?oga=true"),
    ("Applied Research Associates", "https://recruiting.ultipro.com/app1010arai/JobBoard/07442cec-d18e-4589-ab15-8342edc29af7/OpportunityDetail?opportunityId=6c00780a-8285-4087-b87d-e1dc233f1643",
     "https://recruiting.ultipro.com/APP1010ARAI/JobBoard/07442cec-d18e-4589-ab15-8342edc29af7/OpportunityDetail?opportunityId=6c00780a-8285-4087-b87d-e1dc233f1643"),
    ("Cisco", "https://cisco.wd5.myworkdayjobs.com/cisco_careers/job/San-Jose-California-US/Software-Engineer-Intern_2025924", "https://careers.cisco.com/global/en/job/2025924"),
    ("Keysight", "https://jobs.keysight.com/jobs/61986?lang=en-us", "https://careers-keysight.icims.com/jobs/61986/job"),
    ("Visa", "https://visa.wd5.myworkdayjobs.com/Visa_Early_Careers/job/US/Intern_REF091614W", "https://visa.wd5.myworkdayjobs.com/en-US/visa/job/US/Intern_REF091614W-1"),
    ("Magna", "https://wd3.myworkdaysite.com/recruiting/magna/Magna/job/Southfield/Intern_R00260232", "https://magna.wd3.myworkdayjobs.com/en-US/Magna/job/Southfield/Intern_R00260232"),
    ("Figma", "https://www.figma.com/careers/?gh_jid=1234567", "https://job-boards.greenhouse.io/figma/jobs/1234567"),
    ("Notion", "https://jobs.ashbyhq.com/notion/27090d0f-07d3-419b-adaa-837b5e22f947", "https://jobs.ashbyhq.com/notion/27090d0f-07d3-419b-adaa-837b5e22f947/application?embed=true"),
    ("Milwaukee Bucks", "https://workforcenow.adp.com/recruitment.html?cid=77d4d61b&jobId=575730", "https://workforcenow.adp.com/recruitment.html?cid=035c77cb&jobId=575730"),
]
DIFFERENT = [
    ("Oracle", "https://careers.oracle.com/jobs/#en/sites/jobsearch/job/352642", "https://careers.oracle.com/jobs/#en/sites/jobsearch/job/350824"),
    ("Amazon", "https://www.amazon.jobs/jobs/10622152/apply", "https://www.amazon.jobs/jobs/10622148/apply"),
    ("Raytheon", "https://globalhr.wd5.myworkdayjobs.com/rec_rtx/job/US-IA/Software-Engineer-I_01874693", "https://globalhr.wd5.myworkdayjobs.com/rec_rtx/job/US-IA/Software-Engineer-I_01879214"),
    ("CSL", "https://csl.wd1.myworkdayjobs.com/CSL_External/job/PA/Co-Op_R-294684", "https://csl.wd1.myworkdayjobs.com/CSL_External/job/PA/Co-Op_R-294682"),
    ("Brooks Running", "https://careers.brooksrunning.com/us/en/job/P-100099", "https://careers.brooksrunning.com/us/en/job/P-100098"),
    ("WSP", "https://emit.fa.ca3.oraclecloud.com/en/sites/CX_2001/job/TRCR_2026-26961", "https://emit.fa.ca3.oraclecloud.com/en/sites/CX_2001/job/TRCR_2026-28698"),
    ("Acme", "https://acme.recruitee.com/o/ml-intern", "https://acme.recruitee.com/o/data-intern"),
]


@pytest.mark.parametrize("company,a,b", SAME)
def test_same_job_id(company, a, b):
    assert dd.job_id(a) == dd.job_id(b) and dd.keys(a, company, "Intern") & dd.keys(b, company, "Intern")


@pytest.mark.parametrize("company,a,b", DIFFERENT)
def test_different_job_id(company, a, b):
    assert not dd.keys(a, company, "Intern") & dd.keys(b, company, "Intern")


def test_same_number_at_two_companies_is_not_the_same_job():
    a = "https://workforcenow.adp.com/recruitment.html?cid=1&jobId=575730"
    assert not dd.keys(a, "Acme", "Intern") & dd.keys(a.replace("cid=1", "cid=2"), "Globex", "Intern")
    assert not dd.keys("https://careers-a.icims.com/jobs/1000/job", "Acme", "Intern") & dd.keys("https://careers-b.icims.com/jobs/1000/job", "Globex", "Intern")


def test_link_order_company_then_short_then_jobright():
    urls = ["https://jobright.ai/jobs/info/abc", "https://go.vansh.nyc/1VF", "https://jobs.lever.co/x/1"]
    assert sorted(urls, key=dd.link_rank) == urls[::-1]


def test_ingest_merges_by_id_even_when_titles_differ(tmp_path):
    st = State(tmp_path)
    company, a, b = SAME[1]
    i = ing(st)
    i.ingest(row(company=company, title="Software Engineer Intern", url=a, loc="SF"))
    out, jid = i.ingest(row("speedy-swe", company, title="Software Engineering Intern 2027", url=b))
    assert out == "merged" and len(st.jobs) == 1 and st.jobs[jid]["sources"] == ["simplify-intern", "speedy-swe"]


def stored(n, day, url, title="Intern", first=None, **kw):
    first = first or day
    return {"id": f"j_{n:012d}", "company": "Oracle", "title": title, "locations": ["Austin, TX"], "type": "internship", "apply_url": url, "urls": [url],
            "canonical_urls": ["old"], "native_keys": [f"n{n}"], "fuzzy_key": f"oracle|{title.lower()}", "sources": [f"s{n}"], "extra": {},
            "first_seen": f"{first}T09:00:00-05:00", "added_precision": "time", "day": day, "last_seen_day": "2026-12-20", **kw}


def test_cleanup_of_stored_jobs(tmp_path):
    from scripts.rebuild_dedupe import rebuild
    o = "https://careers.oracle.com/jobs/#en/sites/jobsearch/job/"
    lumped = stored(1, "backlog", o + "111111", "Lumped", first="2026-12-09", urls=[o + "111111", o + "222222", o + "333333"])
    jobs = [lumped, stored(2, "backlog", "https://x.com/jobs/4444", "A", first="2026-12-09"), stored(3, "2026-12-15", "https://x.com/en/jobs/4444/apply", "B"),
            stored(4, "2026-12-10", "https://x.com/jobs/5555", "C"), stored(5, "2026-12-12", "https://jobright.ai/jobs/info/" + "a" * 24, "C"),
            stored(6, "2026-12-12", "https://x.com/jobs/6666", "C"),
            stored(7, "2026-12-10", "https://x.com/jobs/7777", "Cook"), stored(8, "2026-12-13", "https://x.com/en/jobs/7777", "Data Intern")]
    (tmp_path / "jobs").mkdir()
    (tmp_path / "jobs" / "2026-12.json").write_text(json.dumps(jobs))
    (tmp_path / "meta.json").write_text(json.dumps({"files": {"f": {"job_ids": [j["id"] for j in jobs]}}}))
    applied = {"j_000000000005": {"at": "x"}}
    st, gone, why, freed = rebuild(tmp_path, applied)
    assert gone == {"j_000000000003": "j_000000000002", "j_000000000005": "j_000000000004", "j_000000000008": "j_000000000007"}
    assert st.jobs["j_000000000007"]["title"] == "Data Intern"                     # a shown job is not lost to a hidden copy
    assert freed == 2 and st.jobs["j_000000000001"]["urls"] == [o + "111111"] and st.jobs["j_000000000001"]["native_keys"] == []
    assert st.jobs["j_000000000002"]["day"] == "2026-12-15"                       # stays on the page where it was shown
    assert list(applied) == ["j_000000000004"] and "j_000000000006" in st.jobs     # two company ids: two openings
    assert st.meta["files"]["f"]["job_ids"] == ["j_000000000001", "j_000000000002", "j_000000000004", "j_000000000006", "j_000000000007"]
    assert all("canonical_urls" not in j for j in st.jobs.values())
    st.save()
    assert rebuild(tmp_path, {})[1:] == ({}, {}, 0)                                # running it again changes nothing


def test_cleanup_joins_two_kept_jobs_linked_by_a_later_one(tmp_path):
    from scripts.rebuild_dedupe import rebuild
    jobs = [stored(1, "2026-12-10", "https://lthc.wd1.myworkdayjobs.com/a/job/R/AI_JR104463", "A", company="Excellus"),
            stored(2, "2026-12-11", "https://careers.univera.com/us/en/job/JR104463", "B", company="Univera"),
            stored(3, "2026-12-12", "https://lthc.wd1.myworkdayjobs.com/u/job/R/AI_JR104463-1", "C", company="Univera")]
    (tmp_path / "jobs").mkdir()
    (tmp_path / "jobs" / "2026-12.json").write_text(json.dumps(jobs))
    (tmp_path / "meta.json").write_text('{"files": {}}')
    st, gone, _, _ = rebuild(tmp_path, {})
    assert list(st.jobs) == ["j_000000000001"] and set(gone.values()) == {"j_000000000001"}


def test_jobs_sharing_a_general_careers_page_stay_separate(tmp_path):
    i = ing(State(tmp_path))
    page = "https://acme.com/careers"
    assert [i.ingest(row(title=t, url=page))[0] for t in ("Data Engineer", "ML Engineer", "Data Engineer")] == ["new", "new", "merged"]

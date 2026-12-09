"""TESTS.md N1-N9."""
from job_radar import normalize as nz


def test_n1_canonical_url():
    assert nz.canonical_url("https://www.Example.com/jobs/1/?utm_source=x&gh_jid=5#top") == "example.com/jobs/1?gh_jid=5"


def test_n2_tracking_param_variants_equal():
    a = "https://www.pinterestcareers.com/jobs/?gh_jid=8443043"
    assert nz.canonical_url(a) == nz.canonical_url(a + "&gh_src=abc")


def test_n3_noise_params_dropped():
    u = "https://job-boards.greenhouse.io/acme/jobs/123?embed=true&mobile=true&needsRedirect=false"
    assert nz.canonical_url(u) == "job-boards.greenhouse.io/acme/jobs/123"


def test_n4_job_id_params_kept():
    assert nz.canonical_url("https://x.com/a?jobId=1") != nz.canonical_url("https://x.com/a?jobId=2")


def test_n5_company_suffixes():
    assert nz.norm_company("Acme, Inc.") == nz.norm_company("ACME Corp") == "acme"
    assert nz.norm_company("Co") == "co"  # never strip to empty


def test_n6_title_noise_removed():
    t = "Software Engineering Intern (Melbourne, FL) Job Details / L3HHCM20"
    assert nz.clean_title(t) == "Software Engineering Intern (Melbourne, FL)"


def test_n7_fuzzy_title_drops_season_and_year():
    assert nz.norm_title("Summer 2027 Software Engineering Internship") == "software engineering intern"
    assert nz.norm_title("Software Engineering Intern (Summer '27)") == "software engineering intern"


def test_n8_unicode_cleanup():
    assert nz.clean_text("🚀 Data​  Engineer\n") == "Data Engineer"
    assert nz.clean_text("Analyste d’affaires") == "Analyste d’affaires"   # letters/punctuation kept


def test_n9_exclude_keywords_word_boundary():
    assert nz.excluded("Senior Software Engineer", ["senior"])
    assert not nz.excluded("Seniority Analyst", ["senior"])


def test_city_and_aggregator():
    assert nz.city("Seattle, WA +8") == "seattle"
    assert nz.city("New York City, NY") == nz.city("New York, NY, United States") == "new york"
    assert nz.city("Remote in USA") == "remote"
    assert nz.is_aggregator("https://jobright.ai/jobs/info/abc") and nz.is_aggregator("https://go.vansh.nyc/1VF")
    assert not nz.is_aggregator("https://jobs.lever.co/x/1")

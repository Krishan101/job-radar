"""TESTS.md W13-W19: site/index.html in headless Chrome with GitHub mocked (no network).
Needs `pip install playwright` and a Chrome/Chromium; skipped otherwise. CHROME env var overrides the browser path."""
import json
import os
import shutil
from pathlib import Path

import pytest

sync_api = pytest.importorskip("playwright.sync_api")
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
if not CHROME:
    pytest.skip("no Chrome/Chromium found", allow_module_level=True)

SITE = (Path(__file__).resolve().parents[1] / "site" / "index.html").read_text()
URL = "https://krishan101.github.io/job-radar/"
RAW = "https://raw.githubusercontent.com/Krishan101/job-radar/main/"
XSS = "<img src=x onerror=window.pwned=1>"


def job(i, day, type_="internship", company=None, title=None, added=None):
    return {"id": f"j_{i:012x}", "company": company or f"Co{i}", "title": title or f"Role {i}",
            "locations": ["Austin, TX, United States", "Remote"], "type": type_,
            "apply_url": f"https://example.com/{i}", "added": added or f"{day}T1{i % 10}:00:00-05:00"}


DAYS = {"2026-12-17": [job(1, "2026-12-17", company="Acme", title="Software Engineer Intern"),
                       job(2, "2026-12-17", "full_time", company="Zeta", title=XSS),
                       job(3, "2026-12-17", company="Beta", title="Data Intern")],
        "2026-12-16": [job(4, "2026-12-16", "full_time", company="Acme", title="Backend Engineer", added="2026-12-16"),
                       job(5, "2026-12-16", company="Gamma", title="ML Intern")]}


class GitHub:
    """Serves the site and raw data; records dispatch requests."""
    def __init__(self, page, applied=None, status=204):
        self.applied, self.status, self.requests = dict(applied or {}), status, []
        page.route("**/*", lambda r: r.abort())                     # nothing reaches the network
        page.route(URL, lambda r: r.fulfill(body=SITE, content_type="text/html"))
        page.route(RAW + "**", self.raw)
        page.route("https://api.github.com/**", self.api)

    def raw(self, route):
        path = route.request.url[len(RAW):].split("?")[0]
        if path == "site-data/index.json":
            body = {"days": [{"day": d, "new": len(js)} for d, js in DAYS.items()]}
        elif path.startswith("site-data/days/"):
            body = DAYS[path.rsplit("/", 1)[1][:-5]]
        elif path == "data/applied.json":
            body = self.applied
        else:
            return route.fulfill(status=404)
        route.fulfill(body=json.dumps(body), content_type="application/json",
                      headers={"Access-Control-Allow-Origin": "*"})

    def api(self, route):
        if self.status == "network":
            return route.abort()
        self.requests.append((route.request.url, route.request.headers.get("authorization"),
                              json.loads(route.request.post_data)))
        route.fulfill(status=self.status, headers={"Access-Control-Allow-Origin": "*"})


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME)
        yield b
        b.close()


@pytest.fixture
def page(browser):
    ctx = browser.new_context()
    pg = ctx.new_page()
    pg.clock.install()
    yield pg
    ctx.close()


def open_site(page, token=None, **kw):
    gh = GitHub(page, **kw)
    if token:
        page.add_init_script(f"localStorage.setItem('jr_token', {json.dumps(token)})")
    page.goto(URL)
    page.wait_for_selector("#rows tr")
    return gh


def btn(page, i):
    return page.locator(f'button[data-id="j_{i:012x}"]')


def test_w13_no_token_lists_jobs_buttons_disabled(page):
    open_site(page)
    assert page.locator("#rows tr").count() == 5
    assert btn(page, 1).is_disabled() and "Add your token" in btn(page, 1).get_attribute("title")


def test_w14_click_sends_one_dispatch(page):
    gh = open_site(page, token="tok123")
    btn(page, 1).click()
    assert btn(page, 1).inner_text() == "⏳"
    page.clock.run_for(3100)
    page.wait_for_timeout(50)
    assert gh.requests == [("https://api.github.com/repos/Krishan101/job-radar/actions/workflows/job-radar.yml/dispatches",
                            "Bearer tok123",
                            {"ref": "main", "inputs": {"mode": "mark", "job_ids": "j_000000000001", "action": "applied"}})]


def test_w15_three_clicks_one_request(page):
    gh = open_site(page, token="t")
    for i in (1, 3, 5):
        btn(page, i).click()
        page.clock.run_for(1000)
    page.clock.run_for(3100)
    page.wait_for_timeout(50)
    assert len(gh.requests) == 1
    assert sorted(gh.requests[0][2]["inputs"]["job_ids"].split(",")) == [f"j_{i:012x}" for i in (1, 3, 5)]


@pytest.mark.parametrize("status,msg", [(401, "401"), (404, "404"), ("network", "Could not save")])
def test_w16_failure_reverts(page, status, msg):
    open_site(page, token="t", status=status)
    btn(page, 1).click()
    page.clock.run_for(3100)
    page.wait_for_function("document.getElementById('error').textContent.length > 0")
    assert btn(page, 1).inner_text() == "☐" and msg in page.inner_text("#error")
    assert page.evaluate("localStorage.getItem('jr_pending')") == "{}"


def test_w17_title_is_text(page):
    open_site(page)
    page.wait_for_timeout(100)
    assert page.locator("#rows img").count() == 0 and page.evaluate("window.pwned") is None
    assert XSS in page.inner_text("#rows")


def test_w18_search_filters_sort(page):
    open_site(page, applied={"j_000000000005": {"at": "x"}})
    rows = lambda: page.locator("#rows tr").evaluate_all("rs => rs.map(r => r.dataset.id.slice(-1))")
    page.fill("#q", "acme")
    assert sorted(rows()) == ["1", "4"]
    page.fill("#q", "data")
    assert rows() == ["3"]
    page.fill("#q", "")
    page.select_option("#type", "full_time")
    assert sorted(rows()) == ["2", "4"]
    page.select_option("#type", "")
    page.select_option("#applied", "yes")
    assert rows() == ["5"]
    page.select_option("#applied", "no")
    page.select_option("#day", "2026-12-16")
    assert rows() == ["4"]
    page.select_option("#applied", "")
    page.select_option("#day", "")
    assert rows()[:3] == ["3", "2", "1"] and rows()[3:] == ["5", "4"]      # newest first, by day then time
    page.select_option("#sort", "company")
    assert rows() == ["1", "4", "3", "5", "2"]                              # Acme x2, Beta, Gamma, Zeta


def test_w19_pending_turns_applied_when_confirmed(page):
    gh = open_site(page, token="t")
    btn(page, 1).click()
    page.clock.run_for(3100)
    page.wait_for_timeout(50)
    assert btn(page, 1).inner_text() == "⏳"
    gh.applied["j_000000000001"] = {"at": "x", "via": "site"}          # the mark run has committed
    page.clock.run_for(30100)
    page.wait_for_function("document.querySelector('button[data-id=\"j_000000000001\"]').textContent === '✅'")
    assert page.evaluate("localStorage.getItem('jr_pending')") == "{}"
    page.reload()                                                       # survives a reload as ✅
    page.wait_for_selector("#rows tr")
    assert btn(page, 1).inner_text() == "✅"

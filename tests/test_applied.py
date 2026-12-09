"""TESTS.md A-series: applied tracking via owner issues."""
import json
import urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo


from job_radar import applied as ap, render as rd
from job_radar.state import State
from tests.test_main import DAY1, cli, root  # noqa: F401  (root is a fixture)
from tests.test_render import SIX, job, state_with

ET = ZoneInfo("America/New_York")
NOW = datetime(2026, 12, 9, 12, 0, tzinfo=ET)
REPO = "Krishan101/job-radar"


def issue(n, title, user="Krishan101"):
    return {"number": n, "title": title, "user": {"login": user}}


def test_a1_parse_title():
    assert ap.parse_title("applied: j_0123456789ab | Acme - SWE") == ("applied", "j_0123456789ab")
    assert ap.parse_title("unapply: j_0123456789ab_2 | x") == ("unapply", "j_0123456789ab_2")
    assert ap.parse_title("Applied j_0123456789ab") is None
    assert ap.parse_title("bug report") is None


def test_a2_to_a6_process(tmp_path):
    st = state_with([job(1, t="10:00"), job(2, day="2026-12-08")], tmp_path)
    st.jobs["j_aaaaaaaaaaaa"] = dict(job(3), id="j_aaaaaaaaaaaa")
    applied = {}
    changed, done = ap.process([
        issue(5, "applied: j_aaaaaaaaaaaa | Acme"),
        issue(6, "applied: j_aaaaaaaaaaaa | again"),          # A2 idempotent
        issue(7, "applied: j_bbbbbbbbbbbb | x", user="someone-else"),  # A3 not the owner
        issue(8, "applied: j_cccccccccccc | x"),              # A4 unknown id
        issue(9, "Feature request"),                          # A6 unrelated
    ], "krishan101", st, applied, NOW)
    assert list(applied) == ["j_aaaaaaaaaaaa"] and applied["j_aaaaaaaaaaaa"]["issue"] == 5
    assert changed == {"2026-12-09"}
    assert [n for n, _ in done] == [5, 6, 8] and "Unknown job id" in done[2][1]
    changed, done = ap.process([issue(10, "unapply: j_aaaaaaaaaaaa | Acme")], "Krishan101", st, applied, NOW)
    assert applied == {} and changed == {"2026-12-09"} and done[0][0] == 10   # A5


def test_a7_render_links_and_counts():
    applied = {"j_2": {"at": "x", "issue": 1}}
    (_, text), = rd.day_pages("2026-12-09", SIX, applied=applied, site_repo=REPO)
    assert "| Company | Role | Location | Added | Apply | Applied |" in text and "| Applied 1" in text
    row1 = next(l for l in text.splitlines() if l.startswith("| Pinterest"))
    url = row1.split("[☐](")[1].rstrip(") |")
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    assert url.startswith(f"https://github.com/{REPO}/issues/new?")
    assert q["title"][0] == "applied: j_1 | Pinterest - Software Engineer Intern - AI Enablement"
    row2 = next(l for l in text.splitlines() if l.startswith("| Anduril"))
    assert "[✅](" in row2 and "unapply" in urllib.parse.unquote(row2)
    rd.page_check("2026-12-09", SIX, [("x", text)])     # H2 still holds with the extra column
    idx = rd.index_md({"2026-12-09": SIX}, applied, REPO)
    assert "**Applied: 1**" in idx and "| [2026-12-09](jobs/2026-12-09.md) | 6 | 3 | 3 | 1 |" in idx


def test_a14_special_characters_encoded():
    j = dict(job(1), company="AT&T", title="SWE #2 / C++")
    url = rd.issue_link(REPO, "applied", j)
    assert "&" not in url.split("?")[1].split("&body=")[0].split("title=")[1]
    assert urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["title"][0] == "applied: j_1 | AT&T - SWE #2 / C++"


def first_dated_job(root):
    return next(j for j in State.load(root / "data").jobs.values() if j["day"] == "2026-12-08")


def test_a8_cli_applied_then_close(root, monkeypatch):  # noqa: F811
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    cli(root, "run", "--seed", now=DAY1)
    j = first_dated_job(root)
    issues = [issue(42, f"applied: {j['id']} | whatever")]
    from job_radar.main import main
    assert main(["applied", "--root", str(root)], list_issues=lambda r, t: issues, now=NOW) == 0
    assert j["id"] in json.loads((root / "data" / "applied.json").read_text())
    page = (root / "jobs" / "2026-12-08.md").read_text()
    assert "Applied 1" in page and page.count("[✅](") == 1
    closed = []
    assert main(["close-issues", "--root", str(root)], close_fn=lambda r, t, d: closed.extend(d) or []) == 0
    assert closed[0][0] == 42 and not (root / ".applied_done.json").exists()
    # A13: a later normal run must keep the ✅ (render reads applied.json)
    cli(root, "render")
    assert "[✅](" in (root / "jobs" / "2026-12-08.md").read_text()
    assert "**Applied: 1**" in (root / "README.md").read_text()


def test_a9_a10_skips_cleanly(root, monkeypatch):  # noqa: F811
    from job_radar.main import main
    cli(root, "run", "--seed", now=DAY1)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    assert main(["applied", "--root", str(root)], list_issues=lambda r, t: 1 / 0) == 0      # no token
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    assert main(["applied", "--root", str(root)], list_issues=lambda r, t: 1 / 0) == 0      # API down


class Resp:
    def __init__(self, body):
        self.b = body

    def read(self):
        return self.b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass


def test_a11_open_issues_skips_pull_requests():
    body = json.dumps([issue(1, "applied: j_aaaaaaaaaaaa"), dict(issue(2, "PR"), pull_request={})]).encode()
    got = ap.open_issues(REPO, "t", opener=lambda req, timeout: Resp(body))
    assert [i["number"] for i in got] == [1]


def test_a12_close_comments_then_closes():
    calls = []

    def opener(req, timeout):
        calls.append((req.get_method(), req.full_url, json.loads(req.data)))
        return Resp(b"{}")
    assert ap.close(REPO, "t", [(42, "Marked as applied")], opener=opener) == []
    assert calls[0][0] == "POST" and calls[0][1].endswith("/issues/42/comments")
    assert calls[1] == ("PATCH", f"https://api.github.com/repos/{REPO}/issues/42",
                        {"state": "closed", "state_reason": "completed"})

"""The Markdown pages and the README."""
from pathlib import Path

import pytest

from job_radar import pages
from job_radar.render import render
from job_radar.state import State

GOLDEN = Path(__file__).parent / "golden" / "day.md"


def job(i, type_="internship", company="Acme", title="Software Engineer Intern", t="10:00", day="2026-12-09",
        locs=("Austin, TX",), url=None):
    return {"id": f"j_{i}", "company": company, "title": title, "locations": list(locs), "type": type_,
            "apply_url": url or f"https://jobs.lever.co/acme/{i}", "first_seen": f"{'2026-12-09' if day == 'backlog' else day}T{t}:00-05:00",
            "day": day, "added_precision": "time", "urls": [], "keys": [], "native_keys": [], "fuzzy_key": f"k{i}",
            "sources": [], "extra": {}, "last_seen_day": day}


SIX = [
    job(1, company="Pinterest", title="Software Engineer Intern - AI Enablement", t="14:07", locs=["San Francisco, CA", "Seattle, WA"]),
    job(2, company="Anduril Industries", title="2027 Firmware Engineer Intern", t="08:47", locs=["Costa Mesa, CA, United States"]),
    job(3, company="Zeta", title="Data Engineer Intern", t="14:07"),
    job(4, "full_time", "Uber", "Software Engineer I - AV Labs", "13:30", locs=["Sunnyvale, CA"]),
    job(5, "full_time", "Amazon", "Software Dev Engineer II | AWS [Pyxis]", "09:05", locs=[]),
    job(6, "full_time", "Old Mission", "Software Engineer - Trading", "09:05",
        url="https://jobs.example.com/apply (1)"),
]


def state_with(jobs, tmp_path):
    st = State(tmp_path / "data")
    for j in jobs:
        st._index(j)
    return st


def test_golden_page():
    (_, text), = pages.day_pages("2026-12-09", SIX, prev_day="2026-12-08")
    assert GOLDEN.exists(), "golden file missing: render it, review it by hand, then save to tests/golden/day.md"
    assert text == GOLDEN.read_text()


def test_idempotent(tmp_path):
    st = state_with(SIX, tmp_path)
    first = render(st, tmp_path)
    assert first and render(st, tmp_path) == []


def test_escaping_keeps_five_columns():
    evil = job(9, company="A|B", title="x `code` [link](y) <script> *b* \n next", locs=["C|D"])
    line = pages.row_md([evil])
    unescaped_pipes = sum(1 for i, ch in enumerate(line) if ch == "|" and (i == 0 or line[i - 1] != "\\"))
    assert unescaped_pipes == 6 and "\n" not in line and "<script>" not in line and "\\`code\\`" in line


def test_empty_section_omitted():
    (_, text), = pages.day_pages("2026-12-09", [j for j in SIX if j["type"] == "internship"])
    assert "<summary><h2>Internships (3)</h2></summary>" in text and "<h2>Full-time" not in text and "Full-time 0" in text


def test_sort_newest_first_then_company():
    (_, text), = pages.day_pages("2026-12-09", SIX)
    order = [l.split(" | ")[0][2:] for l in text.splitlines() if l.startswith("| ") and "Company" not in l]
    assert order == ["Pinterest", "Zeta", "Anduril Industries", "Uber", "Amazon", "Old Mission"]


def test_locations():
    assert pages.fmt_loc(["Costa Mesa, CA, United States"]) == "Costa Mesa, CA"
    assert pages.fmt_loc(["A, NY", "B, CA", "C, WA"]) == "A, NY +2"
    assert pages.fmt_loc([]) == ""


def test_added_time_et_and_dst():
    assert pages.fmt_time("2026-12-09T14:07:00-05:00") == "2:07 PM"
    assert pages.fmt_time("2027-03-14T03:30:00-04:00") == "3:30 AM"


def test_index(tmp_path):
    jobs = SIX[:2] + [job(7, day="2026-12-10", t="11:00"), job(8, "full_time", day="2026-12-10", t="12:00"),
                      job(9, day="backlog", t="09:00")]
    text = pages.readme({d: [j for j in jobs if j["day"] == d] for d in ("2026-12-09", "2026-12-10")}, older=1)
    rows = [l for l in text.splitlines() if l.startswith("| [")]
    assert rows == ["| [2026-12-10](jobs/2026-12-10.md) | 2 | 1 | 1 |", "| [2026-12-09](jobs/2026-12-09.md) | 2 | 2 | 0 |"]
    assert "1 listings from before the first day" in text and "**[Newest jobs](jobs/2026-12-10.md)**" in text


def test_split_and_stale_parts_removed(tmp_path, monkeypatch):
    monkeypatch.setattr(pages, "MAX_ROWS", 4)
    st = state_with(SIX, tmp_path)
    render(st, tmp_path)
    p1, p2 = tmp_path / "jobs/2026-12-09.md", tmp_path / "jobs/2026-12-09-part2.md"
    assert p1.exists() and p2.exists() and "(part 1 of 2)" in p1.read_text() and "[Part 2](2026-12-09-part2.md)" in p1.read_text()
    monkeypatch.setattr(pages, "MAX_ROWS", 1000)
    render(st, tmp_path)
    assert not p2.exists() and "part" not in p1.read_text().splitlines()[0]


def test_backlog_not_rendered(tmp_path):
    st = state_with(SIX + [job(9, day="backlog")], tmp_path)
    render(st, tmp_path)
    assert not (tmp_path / "jobs/backlog.md").exists()
    assert "acme/9" not in (tmp_path / "jobs/2026-12-09.md").read_text()


def test_date_only_precision_shows_dash():
    j = dict(job(1), added_precision="date")
    assert " | - | [Apply]" in pages.row_md([j]) and " | 10:00&nbsp;AM | " in pages.row_md([job(2)])


def test_page_check_passes_on_real_render(tmp_path):
    st = state_with(SIX, tmp_path)
    render(st, tmp_path)  # page_check runs inside; no exception


def test_page_check_catches_missing_job():
    parts = pages.day_pages("2026-12-09", SIX)
    broken = [(n, t.replace(pages.row_md([SIX[2]]) + "\n", "")) for n, t in parts]
    with pytest.raises(pages.PageCheckError, match="5 rows rendered, expected 6") as e:
        pages.page_check("2026-12-09", SIX, broken)
    assert "Zeta / Data Engineer Intern" in str(e.value)


def test_url_with_spaces_and_parens_stays_clickable():
    assert pages.link("https://jobs.example.com/apply (1)") == "https://jobs.example.com/apply%20%281%29"


def test_collapsible_sections_well_formed():
    (_, text), = pages.day_pages("2026-12-09", SIX)
    assert text.count("<details open>") == text.count("</details>") == 2
    lines = text.splitlines()
    for i, l in enumerate(lines):
        if l.startswith("<summary>"):
            assert lines[i + 1] == "" and lines[i + 2].startswith("| Company |")   # GitHub needs the blank line
        if l == "</details>":
            assert lines[i - 1] == ""


def test_openings_share_a_row():
    same = [dict(job(i, t=f"1{i}:00"), fuzzy_key="acme|swe") for i in (1, 2, 3)]
    other_city = dict(job(4, locs=["Boston, MA"]), fuzzy_key="acme|swe")
    (_, text), = pages.day_pages("2026-12-09", same + [other_city])
    row = next(l for l in text.splitlines() if "(3 openings)" in l)
    assert "[Apply](https://jobs.lever.co/acme/3) [2](https://jobs.lever.co/acme/2) [3](https://jobs.lever.co/acme/1)" in row
    assert "**4 new**" in text
    assert sum(l.startswith("| Acme") for l in text.splitlines()) == 2
    pages.page_check("2026-12-09", same + [other_city], [("x", text)])
    with pytest.raises(pages.PageCheckError, match="missing"):
        pages.page_check("2026-12-09", same + [other_city], [("x", text.replace("[2](https://jobs.lever.co/acme/2) ", ""))])

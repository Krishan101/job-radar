"""TESTS.md P1-P15 and F9. Real fixtures in tests/fixtures/sources, exact counts in expected_counts.json."""
import json
from pathlib import Path

import pytest

from job_radar.adapters import FormatError, get_adapter, split_md_row
from job_radar.config import load_config, source_files

FIX = Path(__file__).parent / "fixtures" / "sources"
EXPECTED = json.loads((FIX / "expected_counts.json").read_text())
CFG = {s["id"]: s for s in load_config("config.yaml")["sources"]}


def run(source_id, path, body=None, type_="internship"):
    src = CFG[source_id]
    if body is None:
        body = (FIX / source_id / Path(path).name).read_bytes()
    warnings = []
    rows = get_adapter(src["adapter"]).parse(src, path, type_, body, warnings)
    return rows, warnings


# P14: every real fixture parses to its exact count
@pytest.mark.parametrize("source_id,path,type_", [
    (s["id"], p, t) for s in CFG.values() for p, t in source_files(s)])
def test_p14_exact_counts(source_id, path, type_):
    rows, warnings = run(source_id, path, type_=type_)
    assert len(rows) == EXPECTED[source_id][Path(path).name]
    assert warnings == []
    for r in rows:
        assert r.company and r.title and r.url.startswith("http") and r.type == type_


# simplify_json
def test_p1_only_active_and_visible():
    data = json.loads((FIX / "simplify-intern" / "listings.json").read_text())
    assert sum(not x["active"] for x in data) == 5  # real inactive rows are present
    data[0]["is_visible"] = False                    # hand-made: no hidden rows exist live
    rows, _ = run("simplify-intern", ".github/scripts/listings.json", json.dumps(data).encode())
    assert len(rows) == EXPECTED["simplify-intern"]["listings.json"] - 1


def test_p2_multiple_locations():
    rows, _ = run("simplify-intern", ".github/scripts/listings.json")
    assert any(len(r.locations) >= 2 for r in rows)


def test_p3_vansh_short_link_and_native_key():
    rows, _ = run("vansh-newgrad", ".github/scripts/listings.json")
    assert all(r.short_link and r.url.startswith("https://go.vansh.nyc/") for r in rows)
    assert all(r.native_key.startswith("vanshb03:") for r in rows)
    simp, _ = run("simplify-newgrad", ".github/scripts/listings.json")
    assert not any(r.short_link for r in simp) and simp[0].native_key.startswith("simplifyjobs:")


def test_f9_invalid_json_fails_source():
    with pytest.raises(FormatError, match="invalid JSON"):
        run("simplify-intern", ".github/scripts/listings.json", b'[{"id": "trunc')
    with pytest.raises(FormatError, match="JSON list"):
        run("simplify-intern", ".github/scripts/listings.json", b'{"a": 1}')


# speedyapply_md
def test_p4_salary_only_where_column_exists():
    rows, _ = run("speedy-swe", "README.md")
    assert any(r.extra["salary"] for r in rows)                 # FAANG+ table has Salary
    assert any(r.extra["salary"] is None for r in rows)         # Other table has none


def test_p5_empty_table_is_fine():
    text = (FIX / "speedy-swe" / "README.md").read_text()
    assert "<!-- TABLE_QUANT_START -->\n| Company" in text       # real empty Quant table
    rows, warnings = run("speedy-swe", "README.md")
    assert rows and warnings == []


def test_p6_p7_company_and_apply_link():
    rows, _ = run("speedy-swe", "README.md")
    r = rows[0]
    assert "<" not in r.company and r.company == "Pinterest"
    assert r.url.startswith("https://") and "img" not in r.url


def test_p8_type_from_file():
    src = CFG["speedy-swe"]
    assert dict(source_files(src)) == {"README.md": "internship", "NEW_GRAD_USA.md": "full_time"}


# jobright_md
def test_p9_continuation_row_takes_company_above():
    rows, _ = run("jobright-swe-newgrad", "README.md", type_="full_time")
    assert rows[0].company == "Leonardo DRS" and rows[1].company == "Leonardo DRS"
    assert rows[0].url != rows[1].url


JR_HEAD = "| Company | Job Title | Location | Work Model | Date Posted |\n| ----- | --------- | --------- | ---- | ------- |\n"


def test_p10_continuation_as_first_row():
    body = JR_HEAD + ("| ↳ | **[A](https://jobright.ai/jobs/info/aaaaaaaaaaaaaaaaaaaaaaaa)** | X | Remote | Dec 08 |\n"
                      "| **[Co](https://co.com)** | **[B](https://jobright.ai/jobs/info/bbbbbbbbbbbbbbbbbbbbbbbb)** | Y | Remote | Dec 08 |\n")
    rows, warnings = run("jobright-swe-intern", "README.md", body.encode())
    assert [r.title for r in rows] == ["B"] and "no company above" in warnings[0]


def test_p11_native_id_from_link():
    rows, _ = run("jobright-swe-intern", "README.md")
    assert all(r.native_key and len(r.native_key) == len("jobright:") + 24 for r in rows)
    assert all("utm_" in r.url for r in rows)   # raw URL kept; tracking params removed in M3


def test_p12_bad_links_rejected():
    body = JR_HEAD + ("| **[Co](https://co.com)** | **[A](./static/x.png)** | X | Remote | Dec 08 |\n"
                      "| ↳ | **[B](mailto:hr@co.com)** | X | Remote | Dec 08 |\n"
                      "| ↳ | **[C](https://jobright.ai/jobs/info/cccccccccccccccccccccccc)** | X | Remote | Dec 08 |\n")
    rows, warnings = run("jobright-swe-intern", "README.md", body.encode())
    assert [r.title for r in rows] == ["C"] and len(warnings) == 2


def test_p13_escaped_pipe_and_brackets_in_title():
    body = JR_HEAD + "| **[Co](https://co.com)** | **[SWE \\| Intern [Remote]](https://jobright.ai/jobs/info/dddddddddddddddddddddddd)** | X | Remote | Dec 08 |\n"
    rows, _ = run("jobright-swe-intern", "README.md", body.encode())
    assert rows[0].title == "SWE | Intern [Remote]" and rows[0].native_key.endswith("d" * 24)
    assert split_md_row("| a \\| b | c |") == ["a | b", "c"]


def test_p15_format_change_detected():
    with pytest.raises(FormatError, match="header not found"):
        run("jobright-swe-intern", "README.md", b"# New layout\n\nno table here\n")
    with pytest.raises(FormatError, match="markers"):
        run("speedy-swe", "README.md", b"| Company | Position |\n|---|---|\n")
    bad = b"<!-- TABLE_START -->\n| Firm | Job |\n|---|---|\n| a | b |\n<!-- TABLE_END -->"
    with pytest.raises(FormatError, match="missing columns"):
        run("speedy-swe", "README.md", bad)

import textwrap

import pytest

from job_radar.config import ConfigError, load_config, source_files


def write(tmp_path, text):
    p = tmp_path / "config.yaml"
    p.write_text(textwrap.dedent(text))
    return p


GOOD = """
timezone: America/New_York
sources:
  - {id: a, repo: o/r, adapter: simplify_json, path: x.json, type: internship}
  - {id: b, repo: o/s, adapter: speedyapply_md, files: {README.md: internship, NG.md: full_time}}
"""


def test_real_config_loads():
    cfg = load_config("config.yaml")
    assert len(cfg["sources"]) == 8


def test_defaults_and_files(tmp_path):
    cfg = load_config(write(tmp_path, GOOD))
    assert cfg["fuzzy_window_days"] == 7
    assert source_files(cfg["sources"][0]) == [("x.json", "internship")]
    assert source_files(cfg["sources"][1]) == [("README.md", "internship"), ("NG.md", "full_time")]


@pytest.mark.parametrize("text,msg", [
    ("timezone: [", "invalid YAML"),
    ("sources: []", "missing key: timezone"),
    ("timezone: Mars/Base\nsources: [{id: a}]", "unknown timezone"),
    ("timezone: UTC\nsources: []", "non-empty"),
    ("timezone: UTC\nstart_date: tomorrow\nsources: [{id: a}]", "start_date must be YYYY-MM-DD"),
    ("timezone: UTC\nsources: [{id: a, repo: o/r, adapter: nope, path: p, type: internship}]", "unknown adapter"),
    ("timezone: UTC\nsources: [{id: a, repo: o/r, adapter: jobright_md, type: internship}]", "missing path"),
    ("timezone: UTC\nsources: [{id: a, repo: o/r, adapter: jobright_md, path: p, type: parttime}]", "type must be"),
    ("timezone: UTC\nsources: [{id: a, repo: o/r, adapter: speedyapply_md}]", "needs files"),
    ("timezone: UTC\nsources: [{id: a, repo: bad, adapter: jobright_md, path: p, type: internship}]", "owner/name"),
    ("timezone: UTC\nsources: [{id: a, repo: o/r, adapter: jobright_md, path: p, type: internship},"
     " {id: a, repo: o/s, adapter: jobright_md, path: p, type: internship}]", "duplicate id"),
])
def test_bad_config(tmp_path, text, msg):
    with pytest.raises(ConfigError, match=msg):
        load_config(write(tmp_path, text))


def test_missing_file(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "nope.yaml")

# Job Radar: Tests

Run: `pip install -e ".[dev]"`, then `python -m pytest`. No internet needed. They also run on GitHub after every code change.

Rule: try to break the logic, not just confirm it.

| File in `tests/` | What it checks |
|---|---|
| `test_config.py` | Mistakes in `config.yaml` are caught with a clear message |
| `test_fetch.py` | Retries, time limits, unchanged files, missing files |
| `test_parse.py` | Every source format gives the exact number of listings from real samples; broken rows are skipped; a changed layout is reported |
| `test_normalize.py` | Link, title, company and city cleaning |
| `test_job_id.py` | Company job ids read from real links of many job systems |
| `test_dedupe.py` | The same job is merged, lookalikes stay separate, the apply link is the best one known |
| `test_relevance.py` | Tech and USA rules, on real titles |
| `test_terms.py` | Season read from the source and kept on the job |
| `test_labels.py` | Season, hardware, US place first; pages and website group openings the same way |
| `test_state.py` | Damaged files, failed saves, sudden drops, too many new jobs, day limits in Eastern time, clock changes |
| `test_audit.py` | A lost listing stops the run before anything is saved |
| `test_main.py` | The commands, exit codes and the daily audit |
| `test_render.py` | Day pages and README; special characters; a page with a missing job is caught |
| `test_chart.py` | The graph shows the right numbers and stays readable with odd ones; the counts at the top of the README |
| `test_feed.py` | The website's files equal the stored jobs; no unsafe values in workflow scripts |
| `test_race.py` | Two changes pushed at the same moment both survive |

Samples: `tests/fixtures/sources/` has real lines from each source, `expected_counts.json` the exact numbers, `tests/golden/day.md` a page checked by hand.

Checked by hand on live data after a larger change:

1. `python scripts/check_sources.py` finds nothing missing (it also runs daily on GitHub).
2. `python -m job_radar audit --dry-run` reports 0 problems.

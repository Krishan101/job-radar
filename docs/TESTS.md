# Test Spec

Test IDs are referenced in CHECKLIST.md and the gates in PLAN.md. *(real)* = taken from live repos on 2026-12-09.
Fixtures: `tests/fixtures/sources/` (trimmed real snapshots, exact counts in `expected_counts.json`) and `tests/fixtures/cases/` (hand-written).

Run `pytest -q`. All tests are offline. L-series checks use the network and are run by hand at gates.

## F. Fetch (`test_fetch.py`, HTTP mocked)

| ID | Case | Expected |
|---|---|---|
| F1 | 200 with body | Body returned, ETag saved |
| F2 | Next call sends `If-None-Match`, server returns 304 | Status `unchanged`, no parse, counted as success |
| F3 | 404 | Source error, other sources processed |
| F4 | 503, 503, 200 | Succeeds on 3rd try |
| F5 | 429 three times | Source fails, run continues |
| F6 | Timeout | Source fails, run continues |
| F7 | All sources fail | Exit non-zero, state untouched |
| F8 | URL format | `https://raw.githubusercontent.com/<repo>/HEAD/<path>` |
| F9 | Invalid / truncated JSON | Source fails, no state change |

## P. Parse (`test_parse.py`)

| ID | Adapter | Case | Expected |
|---|---|---|---|
| P1 | simplify_json | Real fixture (30 active, 5 inactive) + hand-written `is_visible: false` row | Only active + visible rows |
| P2 | simplify_json | Row with 3 locations | List of 3 |
| P3 | simplify_json | vansh URL `https://go.vansh.nyc/1VF` *(real)* | Marked short link, native key `vanshb03:<uuid>` |
| P4 | speedyapply_md | FAANG+ (6 cols), Quant, Other (5 cols) *(real)* | All tables parsed, salary only where the column exists |
| P5 | speedyapply_md | Empty Quant table *(real)* | 0 rows from it, no error |
| P6 | speedyapply_md | `<a href=...><strong>Pinterest</strong></a>` | Company `Pinterest` |
| P7 | speedyapply_md | Apply cell `<a href="URL"><img alt="Apply"></a>` | URL extracted |
| P8 | speedyapply_md | `README.md` vs `NEW_GRAD_USA.md` | internship vs full_time |
| P9 | jobright_md | `↳` row after "Leonardo DRS" *(real)* | Company `Leonardo DRS` |
| P10 | jobright_md | `↳` as first data row | Row rejected with warning, rest parsed |
| P11 | jobright_md | Link `jobright.ai/jobs/info/6aceb5084391691a335ae4db?utm_...` | Native key `jobright:6aceb5084391691a335ae4db` |
| P12 | any | Apply link `./static/x.png` or `mailto:` | Row rejected with warning |
| P13 | any | Escaped `\|` and brackets in title | Parsed intact |
| P14 | all 8 | Real fixtures | Exact counts from `expected_counts.json` |
| P15 | markdown | Markers / header missing | Source fails "format not recognized" |

## N. Normalize (`test_normalize.py`)

| ID | Input | Expected |
|---|---|---|
| N1 | `https://www.Example.com/jobs/1/?utm_source=x&gh_jid=5#top` | `example.com/jobs/1?gh_jid=5` |
| N2 | `?gh_jid=8443043` vs `?gh_jid=8443043&gh_src=abc` | Same |
| N3 | `?embed=true&mobile=true&needsRedirect=false` | Params dropped |
| N4 | `?jobId=1` vs `?jobId=2` | Different |
| N5 | `Acme, Inc.` / `ACME Corp` | `acme` |
| N6 | `Software Engineering Intern (Melbourne, FL) Job Details / L3HHCM20` *(real)* | Display `Software Engineering Intern (Melbourne, FL)` |
| N7 | `Summer 2027 Software Engineering Internship` | Fuzzy key drops `summer 2027` |
| N8 | Emoji, NBSP, curly quotes | Cleaned, NFKC |
| N9 | Title `Senior Software Engineer`, `exclude_title_keywords: [senior]` | Skipped and counted |

## D. Dedupe (`test_dedupe.py`)

| ID | Case | Expected |
|---|---|---|
| D1 | Same Simplify UUID twice | 1 job, `last_seen_day` updated |
| D2 | Simplify + speedyapply, URLs differ only by tracking params | 1 job, 2 sources |
| D3 | Amazon "Software Engineering Intern", SF, `/jobs/10621266` vs `/jobs/10621265` *(real)* | 2 jobs |
| D4 | jobright + Simplify, same company/title/city | 1 job, `apply_url` = Simplify direct URL |
| D5 | Same company + title, different cities | 2 jobs |
| D6 | Fuzzy match, existing `last_seen_day` 5 days ago | Duplicate |
| D7 | Fuzzy match, existing `last_seen_day` 8 days ago | New job |
| D8 | Logged yesterday, still listed today | Stays on yesterday's page only |
| D9 | Gone 30 days, back with same URL | Not re-logged |
| D10 | Resolved vansh link matches a URL in state | Merged |
| D11 | vansh resolution fails | Aggregator rules apply |
| D12 | Same new job twice in one run (two sources) | 1 job, 2 sources |
| D13 | Merge adds a better URL | `id` unchanged, `apply_url` upgraded |
| D14 | Intern source and new-grad source disagree on type | First type kept, logged |
| D15 | jobright "Microsoft / Software Engineer / Redmond" when 2 such direct-link jobs exist | New job (ambiguous fuzzy match) |

## B. First-run backfill (`test_dedupe.py`, `test_state.py`)

| ID | Case | Expected |
|---|---|---|
| B1 | Posted parsing: epoch, `1d` with file base date, `Dec 08`, `Dec 31` seen in January, `Today` | Dec 8 exact / Dec 7 / Dec 8 / previous year / unknown |
| B2 | Seed: Simplify posted Dec 8 14:07 | Day 2026-12-08, Added 2:07 PM |
| B3 | Seed: posted Dec 7 | backlog (tracked, not shown) |
| B4 | Seed: jobright `Dec 09` | Day 2026-12-09, Added `-` |
| B5 | Seed: speedyapply `0d` with file committed 6:23 PM ET Dec 8, run at 5:30 AM Dec 9 | Day 2026-12-08 (not Dec 9) |
| B6 | Seed: speedyapply with commit time unknown | Not placed (backlog) |
| B7 | After seed: posted date ignored | Day = first seen |

## R. Render (`test_render.py`, golden files)

| ID | Case | Expected |
|---|---|---|
| R1 | Fixed state of 6 jobs | Equals `tests/golden/day.md` byte for byte |
| R2 | Render twice | Identical (idempotent) |
| R3 | `|`, `[`, `]`, backticks, `<script>`, newline in fields | Escaped, 5 columns preserved |
| R4 | No full-time jobs that day | Full-time section omitted, counts right |
| R5 | Sort | Newest first, ties by company A-Z |
| R6 | 3 locations | `First +2`; `, United States` trimmed |
| R7 | Added time | `2:07 PM` in ET, including on a DST day |
| R8 | Index | Newest first, counts match pages |
| R9 | 1,001 rows | Split into `-part2.md`, linked |
| R10 | Backlog jobs | Not rendered; no `backlog.md`; count shown in index |
| R11 | Date-only Added | Shows `-` |
| R12 | Collapsible sections | Balanced `<details open>`, blank line after `<summary>` and before `</details>` |
| R13 | Added time | `2:07&nbsp;PM` (no wrap) |

## S. State and pipeline (`test_state.py`, `test_main.py`)

| ID | Case | Expected |
|---|---|---|
| S1 | Exception mid-write | Old shard still valid |
| S2 | Corrupt shard | Abort, nothing written |
| S3 | `meta.json` says seeded, shards missing | Abort, no re-seed |
| S4 | No state at all | Seed mode |
| S5 | Source drops 900 -> 50 rows | Source skipped this run, warning |
| S6 | Source returns 0 rows | Same as S5 |
| S7 | 2,500 new jobs in a normal run | Abort, nothing written |
| S8 | Found 23:50 ET (UTC is next day) | `day` = ET date |
| S9 | DST change day (2027-03-14) | Correct day and Added time |
| S10 | Run with no changes | No files modified |
| S11 | Run summary | One line per source |
| S12 | Seed, then run again on the same fixtures | 0 new, no file changes |
| S13 | Third run with 3 rows added to one fixture | Exactly 3 new on today's page |

## H. Completeness checks (`test_audit.py`)

| ID | Case | Expected |
|---|---|---|
| H1a | A row's job id is lost during ingest (simulated) | Run aborted "collection check failed", nothing written |
| H1b | Normal fixture run | Check passes; new + merged + skipped == rows for every source |
| H2a | Rendered page missing one job (simulated) | Page check fails, names the job |
| H2b | Normal render | Check passes for every day and every part |
| H3a | Audit after a clean seed | Every listing tracked: pass, pages complete, 0 problems, 0 late catches |
| H3b | One listing deleted from state (simulated miss), audit 2 days later | Re-added, reported as 1 late catch with its title |
| H3c | One source's format breaks | Audit exits 1, AUDIT.md names the source and error |
| H3d | Audit with no stored data | Exits 1, "tracked: FAIL" |
| H3e | Audit with a fetcher that answers 304 to any ETag | Audit sends no ETags; rows re-read > 0 |

## A. Applied tracking (`test_applied.py`)

| ID | Case | Expected |
|---|---|---|
| A1 | Title parsing | `applied:` / `unapply:` + job id parsed; anything else ignored |
| A2 | Same job marked twice | Recorded once |
| A3 | Issue opened by someone other than the owner | Ignored, not closed |
| A4 | Unknown job id | Issue closed with "Unknown job id", nothing changed |
| A5 | `unapply:` | Removed from applied list, day re-rendered |
| A6 | Unrelated issue | Left alone |
| A7 | Render | Applied column, ☐ link with correct prefilled title, ✅ with unapply link, counts on page and README, H2 page check still passes |
| A8 | CLI `applied` then `close-issues` | applied.json written, page shows ✅, issue closed after, done-file removed |
| A9 / A10 | No token / GitHub API down | Skipped, exit 0 (never blocks the job run) |
| A11 | Issues API returns a pull request | Skipped |
| A12 | Close | Comment, then PATCH state closed |
| A13 | Later render | ✅ kept |
| A14 | Company/title with `&`, `#`, `/`, `+` | URL-encoded correctly |

## K. Job-system ID matching (v1.1.1, `test_ats.py`, `test_merge.py`)

| ID | Case | Expected |
|---|---|---|
| K1 | Workday `/en-US/` vs `/en-us/` vs no locale *(real: Intel, Toyota, Motorola)* | Same key |
| K2 | Workday site-name case `TrimbleCareers` vs `trimblecareers` *(real)* | Same key |
| K3 | `wd3.myworkdaysite.com/recruiting/magna/...` vs `magna.wd3.myworkdayjobs.com/...` *(real: Magna)* | Same key |
| K4 | Workday repost suffix `_R8567` vs `_R8567-1` | Same key |
| K5 | Workday different req ids, same title/city *(real: Raytheon 01874693 vs 01879214)* | Different keys |
| K6 | iCIMS `careers-peraton.icims.com/jobs/182597/.../job` vs `peraton.jibeapply.com/jobs/182597?icims=1` vs `?mobile=true` *(real)* | Same key |
| K7 | iCIMS on company domain `jobs.keysight.com/jobs/58523?icims=1` vs `careers-keysight.icims.com/jobs/58523/job` *(real)* | Same key |
| K8 | iCIMS same number, different companies | Different keys |
| K9 | Greenhouse `?gh_jid=123` on company site vs `job-boards.greenhouse.io/x/jobs/123` | Same key |
| K10 | Lever `/<uuid>` vs `/<uuid>/apply`; Ashby `/<uuid>` vs `/<uuid>/application` | Same key |
| K11 | Amazon `/jobs/10622152` vs `/jobs/10622148` *(real)* | Different (no key, or different keys) |
| K12 | Unknown system | No key; existing rules unchanged |
| K13 | Ingest: second source sends a Workday variant of a stored job | Merged, no new job |
| K14 | Merge: 3 copies on 2 days | One job, earliest day/time/id kept, all sources/URLs merged |
| K15 | Merge: dropped copy was applied | Kept job is applied |
| K16 | Merge run twice | Second run changes nothing |
| K17 | Merge: `meta.json` job ids | Dropped ids remapped to kept id |
| K18 | After merge on live data | Audit: all tracked, all pages complete, 0 problems; duplicate check finds 0 job-system-key groups |

## W. Website and mark command (v1.2, `test_mark.py`, `test_site_data.py`, site checks)

| ID | Case | Expected |
|---|---|---|
| W1 | `mark --ids j_a --action applied` | `applied.json` updated, day page shows ✅, exit 0 |
| W2 | Same id marked twice | Recorded once |
| W3 | `unapply` | Removed, page shows ☐ again |
| W4 | Several ids in one call (batched clicks) | All recorded in one commit |
| W5 | Unknown id (well-formed) | Skipped with a message, others still applied, exit 0 |
| W6 | Malformed id (`j_x; rm -rf`, empty, too long) | Rejected before anything is written, exit 2 |
| W7 | Site data export | `index.json` counts and per-day files match state; backlog excluded; only needed fields |
| W8 | Export twice / no changes | Byte-identical files, no commit |
| W9 | Mark run and regular run push the same day page at the same time (local git harness) | Both land; final page matches the data exactly |
| W10 | 5 mark runs racing (harness) | All 5 ids in `applied.json` |
| W11 | Workflow scripts | No `${{ inputs.* }}` / `${{ github.event.* }}` inside `run:`; actionlint + shellcheck clean |
| W12 | Mark runs | Not in the `job-radar` concurrency group |
| W13 | Site, no token | Jobs listed, buttons disabled with a "add token" hint |
| W14 | Site, token set, click | One `POST .../dispatches` with `{"ref":"main","inputs":{"mode":"mark","job_ids":...,"action":"applied"}}` and `Authorization: Bearer` header (fetch mocked) |
| W15 | Site, 3 clicks within 3 s | One request with 3 ids |
| W16 | Site, request fails (401/404/network) | Button reverts, error shown |
| W17 | Site, title `<img src=x onerror=alert(1)>` | Shown as text, no element created |
| W18 | Site search/filters/sort | Search by company/role, filter type / applied / date, sort newest or company |
| W19 | Site, `applied.json` confirms | Pending becomes ✅ |

W13 to W19 run in headless Chrome (`tests/test_site_browser.py`, needs `pip install playwright`; skipped without it). W9/W10 run the workflow's own push scripts against a local git origin (`tests/test_race.py`).

Live checks: **L10** Pages site loads on laptop and phone; **L11** a click on the phone shows ✅ on the laptop after refresh; **L12** 10 rapid clicks all recorded; **L13** next daily audit still passes.

## M. Command line (`test_main.py`)

| ID | Case | Expected |
|---|---|---|
| M1 | `run` with no stored data | Exit 1, nothing written |
| M2 | Bad config | Exit 2 |
| M3 | `run --dry-run` with new rows | Exit 0, repo byte-for-byte unchanged |
| M4 | Every source fails | Exit 1 |
| M5 | `render` | Rebuilds a deleted day page |

## L. Live checks (manual, at gates)

| ID | Check | Pass | Gate |
|---|---|---|---|
| L1 | Fetch all 8 sources | All 200 | G1 |
| L2 | Fetch again | All 304 | G1 |
| L3 | `python3 scripts/live_parse_check.py`: parsed rows vs independent count of rows in each live file (JSON: active+visible; markdown: table rows) | Within 5% | G2 |
| L4 | `python3 scripts/live_seed_check.py`: seed on live data; speedyapply/Simplify merges equal the independent shared-URL count; forced full re-parse adds 0 | Pass | G3 |
| L5 | Rendered page on github.com | Looks right (you) | G4 |
| L6 | CLI on live data in a scratch copy: `run --seed`, `run` x2, `audit`, `run --dry-run` | Runs 2-3 add 0 with identical files; audit 0 problems; dry run leaves files untouched | G5 |
| L7 | Resolve 5 vansh links in Actions | All resolve | G6 |
| L8 | 48h in Actions | No failures, no empty commits | G6 |
| L9 | `AUDIT.md` after go-live | 0 missing | G6 |

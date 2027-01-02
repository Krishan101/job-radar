# Job Radar: Plan

How this repo works and why. What is left to do is in [CHECKLIST](CHECKLIST.md), what was done is in [LOG](LOG.md), the tests are in [TESTS](TESTS.md).

## Purpose

Collect new tech internships and new-grad jobs in the USA from 8 community job boards, every 15 minutes, and list each job once, on the day it was first seen.
This repo knows nothing about applications. The website and the application tracker are in [job-tracker](https://github.com/Krishan101/job-tracker).

## How a job gets here

```mermaid
flowchart LR
  A[8 source repos] -->|every 15 min| B[Read every listing]
  B --> C{Already stored?}
  C -->|yes| D[Add the source to that job]
  C -->|no| E[Store as new, day = today]
  D --> F[(data/jobs)]
  E --> F
  F --> G{Tech and USA?}
  G -->|yes| H[jobs/DAY.md and site-data/days/DAY.json]
  G -->|no| I[jobs/hidden.csv, with the reason]
  H -->|read live| J[job-tracker website]
```

1. **Read.** Every source file is read in full each time, so a skipped or failed run is caught up by the next one. An unchanged file is not downloaded again.
2. **Match.** See "Same job or not" below.
3. **Store.** `data/jobs/YYYY-MM.json` is the only source of truth. All other files are made from it and can be rebuilt with `python -m job_radar render`.
4. **Publish.** The pages and the website's files are written in the same step from the same jobs, so they cannot differ.

## Who uses what

Made from the imports in the code. An arrow means "uses", and the text names the main functions used.

```mermaid
flowchart TD
  main -->|run| pipeline
  main -->|render| render
  main -->|load_config| config
  main -->|State| state
  main -->|fetch_source, last_commit_time| fetch
  pipeline -->|fetch_source| fetch
  pipeline -->|get_adapter| adapters
  pipeline -->|keys, same_listing, link_rank| dedupe
  pipeline -->|resolve_short_link| resolve
  pipeline -->|State| state
  pipeline -->|clean_title, fuzzy_key| normalize
  pipeline -->|source_files| config
  fetch -->|source_files| config
  render -->|day_pages, page_check, readme| pages
  render -->|day_rows, index| feed
  render -->|hidden_reason| relevance
  render -->|svg, full_days| chart
  pages -->|full_days| chart
  render -->|atomic_write| state
  pages -->|openings, places| labels
  feed -->|openings, places, seasons, is_hardware| labels
  feed -->|sort_key| pages
  labels -->|abroad| relevance
  labels -->|cities, region, same_term| normalize
  dedupe --> normalize
  relevance --> normalize
```

| File in `job_radar/` | What it does |
|---|---|
| `main.py` | Commands: run, audit, render |
| `config.py` | Reads and checks `config.yaml` |
| `fetch.py` | Downloads, with retries |
| `adapters/` | One reader per format: Simplify and vanshb03 (JSON), speedyapply, Jobright |
| `normalize.py` | Cleans names, titles, places and links |
| `dedupe.py` | Same job or not |
| `resolve.py` | Follows vanshb03's short links to the company page |
| `pipeline.py` | One run, from download to stored jobs |
| `state.py` | Loads and saves `data/` safely |
| `relevance.py` | Tech and USA rules |
| `labels.py` | Season, software or hardware, US place first, which openings share a row |
| `pages.py` | The Markdown pages and the README |
| `chart.py` | The graph in the README |
| `feed.py` | The website's files |
| `render.py` | Writes all files made from the stored jobs |

## Sources

| Id | Repo | Format |
|---|---|---|
| `simplify-intern`, `simplify-newgrad` | SimplifyJobs/Summer2027-Internships, New-Grad-Positions | JSON |
| `vansh-intern`, `vansh-newgrad` | vanshb03/Summer2027-Internships, New-Grad-2027 | JSON, short links |
| `speedy-swe`, `speedy-ai` | speedyapply/2027-SWE-College-Jobs, 2027-AI-College-Jobs | Tables, internship and new-grad files |
| `jobright-swe-intern`, `jobright-swe-newgrad` | jobright-ai/2026-Software-Engineer-Internship, 2026-Software-Engineer-New-Grad | Table, links to Jobright's own pages |

- Listings switched off by Simplify or vanshb03 (`active` or `is_visible` false) are skipped.
- Internship or full-time comes from the source file, not from the title.
- Jobright's repos named 2026 are their current ones (checked 2027-01-02).

## Same job or not

1. Same id in the source repo: same job.
2. Same company job id, read from the apply link: same job. 99% of company links have one.
3. A listing without a company link (Jobright): compared by company, title, season and city with jobs seen in the last 30 days.

Two different company job ids are never merged. If title, city and day are the same, they share one row, such as "(3 openings)".
Apply link: the company's page first, then the vanshb03 short link, then Jobright.

## What is shown

- **Tech roles only.** Rules on the title in `relevance.py`. Unclear titles such as "Engineering Intern" are shown, because hiding a real job is worse.
- **USA only.** Hidden only when every location is abroad.
- **From 2026-12-08.** Older listings are stored with `day: "backlog"`, so they never show up as new.

## Stored job

`id`, `company`, `title`, `locations`, `type`, `apply_url`, `urls`, `native_keys`, `keys`, `fuzzy_key`, `sources`, `first_seen`, `added_precision`, `day`, `last_seen_day`, `extra` (season, pay, posted date as the source wrote it).
`id`, `day` and `first_seen` never change.

## Website's files

`site-data/index.json` has the number of jobs per day. `site-data/days/<day>.json` has one entry per job: `id`, `company`, `title`, `type`, `apply_url`, `locations` (USA first), `added`, and when known `terms`, `seasons`, `area` ("hardware") and `same` (id of the first opening in a shared row). The website decides none of this itself.

## Checks that nothing is lost

| When | Check | If it fails |
|---|---|---|
| Every run | Every listing read is stored and can be found again | Nothing is saved, the run fails |
| Every run | A file with under 20% of its usual listings is treated as broken | That source is skipped until the next run |
| Every run | No more than 2,000 new jobs at once | Nothing is saved, the run fails |
| Every run | Every day page has every job and every link | The run fails |
| Daily, 6:09 AM | Audit: all sources read from scratch, all pages checked | `AUDIT.md` shows it, the run fails |
| Daily, after the audit | `scripts/check_sources.py` compares the boards' data files and the pages people see on GitHub with the stored jobs. It shares no code with the rest | It reads again once, then lists what is missing and the run fails |

A failed run sends an email from GitHub. A source that is briefly offline is a warning, not a failure.

## Automation

- cron-job.org starts a run every 15 minutes and the audit at 6:09 AM Eastern. GitHub's own schedule is the backup, because it is often late.
- The timer's token can only start workflows in this repo. It is stored only at cron-job.org and ends 2027-12-10.
- Runs wait for each other. If another change was pushed meanwhile, the run adds its jobs on top and rebuilds the pages.

## Commands

```
pip install -e ".[dev]"
python -m job_radar run          # one normal run
python -m job_radar audit        # read everything again, write AUDIT.md
python -m job_radar render       # rebuild pages and website files from data/
python -m job_radar run --seed   # first run only, when data/ is empty
```

`--dry-run` works on a temporary copy, `--root DIR` on another folder. Exit codes: 0 fine, 1 failed or audit found problems, 2 mistake in `config.yaml`.

## Known limits

- One job posted by two sister companies can appear twice until a link connects them (1 case in about 19,300).
- Jobright copies listed side by side can leave one extra row when the company link arrives later.
- Jobs closed by the company are not marked as closed.
- The git history grows by about 1.5 MB a day, because every stored job has the day it was last seen. GitHub advises staying under 1 GB, which is well over a year away.

## Left out (2027-01-02)

| Idea | Why not |
|---|---|
| Mark closed jobs | Only the last 48 hours are looked at, and about 6% of those have left the boards |
| Posted date | Only about 8% of jobs from the last 48 hours were posted over a week before |
| Role categories, daily digest | Dropped by Krishan |

# Job Radar: Checklist

Companion to `PLAN.md` and `TESTS.md`. Edge-case IDs (A1, B3...) refer to PLAN section 9; test IDs (F1, P5...) to TESTS.md.
A milestone is done only when its gate passes.

## v2 (current work, agreed 2027-01-01)

Two public repos: `job-radar` collects and posts jobs, a second repo holds the website and application tracker. Free services only. Tick items here; everything below this section is history. What was done and when is in [LOG.md](LOG.md), updated with every change.

### Step 1. Cleanup
- [x] Audit: temporary source outages (timeout, 429, 5xx) are warnings; real problems still fail. 168 tests green locally
- [x] Duplicate daily audit schedule removed from the workflow (cron-job.org keeps the 6:09 AM one)
- [x] Pushed to `main`, tests green in Actions
- [x] Next run and a manual audit pass (16,886 listings, 0 problems)
- [x] Merged branch `v1.1.1-ats-dedupe` deleted
- [x] Unused tokens `job-radar-site` and `colab-access` deleted (you)

### Step 2. Tech jobs in the USA only
- [x] Definition of "tech" confirmed (you): business analysts and hardware stay; product managers, technicians and general quality assurance are hidden
- [x] Title rules written, with tests from real titles
- [x] USA only: a job is hidden when every location is abroad
- [x] Log of hidden jobs: `jobs/hidden.csv`
- [x] Dry run on live data: list and counts reviewed (you)
- [x] Applied to new and already listed jobs: 7,855 -> 6,032 shown, audit 0 problems

### Step 3. New dedupe
- [x] New matching rules designed and approved (you): company job id first, company link preferred, one row per group of openings
- [x] Built with tests: reposts merge, different openings with the same title stay separate
- [x] Old matching code removed
- [x] Dry run: before and after counts reviewed (you)
- [x] Attempts to break it: 6 weaknesses found and fixed
- [x] Applied, audit 0 problems
- [x] Empty-source drill: stored jobs are not wiped (A10, G1)
- [ ] 3 day pages spot-checked (you), closes G6

### Step 4. Two repos
- [x] Website repo name (`job-tracker`) and statuses (Applied, Interviewing, Offer, Rejected) chosen (you)
- [ ] Website repo created, GitHub Pages on
- [ ] Statuses saved in the browser at once; optional sync through GitHub issues, owner only, several jobs at once; reminder after 6 hours
- [ ] Status reading and saving kept in one file, so Firebase or Cloudflare can replace it later
- [ ] 4 applied marks moved
- [ ] Website, Applied column, issue handling and `mark` removed from `job-radar`
- [ ] One status update works end to end; `job-radar` run and audit still pass

### Step 5. Website
- [ ] New UI for laptop and phone
- [ ] Recent days load first, older days through filters
- [ ] Filters: type, date, status, location, season (January/spring), software / hardware
- [ ] Checked on laptop and phone (you)

### Step 6. Browser tests
- [ ] Updated for the new UI
- [ ] Running in Actions, not skipped

### Step 7. Docs
- [ ] PLAN, TESTS and README match the final setup (wrong file names, old website and token sections)

### Step 8. Firebase (last, after the website is finished)
- [ ] Firebase project on the free plan, no card (you)
- [ ] Google sign-in, and rules that let only your account read or change statuses
- [ ] Automatic sync; statuses moved over; GitHub issue sync and reminder removed
- [ ] Attempts to read or change statuses without your login are refused

### Later
- [ ] Closed jobs still listed
- [ ] Role categories (PLAN section 12)
- [ ] Posted column
- [ ] Daily digest
- [ ] Renew the `job-radar-timer` token before 2027-12-10 (you)

---

## G0. Plan
- [x] Source repos analyzed (PLAN section 2)
- [x] Scope simplified: type split only, 2 noisy repos dropped
- [x] Plan, checklist, test spec approved
- [x] GitHub repo created: Krishan101/job-radar (public)
- [x] Docs pushed to the repo

## M1. Foundation  ->  G1
- [x] Local scaffold: `config.yaml`, package layout, `pyproject.toml`
- [x] Trimmed real fixtures for all 8 sources with exact counts
- [x] Config loader with validation (tests/test_config.py)
- [x] Fetch via `raw.githubusercontent.com/<repo>/HEAD/<path>` (B1) - F8
- [x] ETag / 304 (B6) - F1, F2
- [x] Persist ETags in `data/meta.json` after the state write (done in M3, see PLAN B6)
- [x] Retries + timeouts (B3, B5) - F4, F5, F6
- [x] Per-source error isolation (B2, B4) - F3, F7
- [x] **G1** passed 2026-12-09: L1 all 10 files 200 (31 MB, 6s), L2 all 304, fake repo 404 isolated; 23 tests green

## M2. Adapters  ->  G2
- [x] `simplify_json` (A5) - P1, P2, P3
- [x] `speedyapply_md` (A3, A4) - P4 to P8
- [x] `jobright_md` (A2) - P9, P10, P11
- [x] Bad links, escaped pipes in source (A7, A8) - P12, P13
- [x] Format-change / invalid JSON detection (A9) - P15, F9
- [x] Exact count per fixture - P14
- [x] **G2** passed 2026-12-09: L3 all 10 live files parsed with 0% difference and 0 warnings (15,507 rows); 47 tests green

## M3. Normalize, dedupe, state  ->  G3
- [x] Text cleaning, title noise, exclude keywords (A11) - N5 to N9
- [x] Canonical URL - N1 to N4
- [x] vansh short-link resolution, cached in job URLs (A12) - D10, D11 (live check in Actions at G6)
- [x] Dedupe: native key -> URL -> windowed fuzzy, ambiguity rule - D1 to D15
- [x] Monthly shards + `meta.json`, atomic writes (G1) - S1
- [x] Refuse corrupt/missing state (G2) - S2, S3
- [x] Seed mode (C7) - S4
- [x] Sanity check per file (A10) - S5, S6
- [x] Kill switch (G4) - S7
- [x] ET day boundary, DST (E1, E2) - S8, S9
- [x] H1 collection check in the pipeline - H1a, H1b (passes on full live seed)
- [x] **G3** passed 2026-12-09: L4 live seed 15,507 rows -> 13,487 jobs in 4.8s; speedyapply/Simplify merges 592 = independent URL count; forced full re-parse adds 0; 8/8 deliberate code breaks caught by tests; 83 tests green

## M4. Rendering  ->  G4
- [x] Day page: header counts, nav, Internships / Full-time tables
- [x] Columns: Company, Role, Location, Added, Apply
- [x] Escaping (A8) - R3
- [x] Sort, location, time formatting - R5, R6, R7
- [x] Changed days only, full regeneration (E4) - R2, R4
- [x] Index README; backlog tracked but not rendered - R8, R10, R11
- [x] Split guard (F4) - R9
- [x] Golden-file test (reviewed by hand) - R1
- [x] H2 page check after every render - H2a, H2b
- [x] First-run backfill from `start_date` with source posted dates (C7) - B1 to B7
- [x] Collapsible Internships / Full-time sections, non-wrapping Added time - R12, R13
- [x] Live preview rendered and pushed to branch `preview` (Dec 8: 331 jobs; page check passed)
- [x] **G4** passed 2026-12-09: preview reviewed and approved (you); layout tweaks applied

## M5. End-to-end locally  ->  G5
- [x] CLI: `run`, `run --seed`, `audit`, `render`, `--dry-run`, `--root`; exit codes 0/1/2 - M1 to M5
- [x] Run summary per source, also to the Actions job summary (G3) - S11
- [x] No-change run writes nothing (F3) - S10
- [x] Pipeline tests - S12, S13
- [x] H3 daily audit command writing `AUDIT.md` - H3a to H3e
- [x] **G5** passed 2026-12-09: L6 live CLI: seed 13,619 jobs in 7s; runs 2-3 add 0, files identical; audit re-read 15,480 listings, 0 problems; dry run untouched; 6 deliberate breaks caught; 120 tests green

## M6. Automation and go-live  ->  G6
- [x] Workflow: cron `2,17,32,47 * * * *` + daily audit cron + `workflow_dispatch` (run/seed/audit); actionlint + shellcheck clean
- [x] `permissions: contents: write` in the workflow (repo setting change was not needed: bot commit succeeded)
- [x] `concurrency: job-radar`, no cancel-in-progress (F1)
- [x] Commit only on change; rebase + retry push (F2, F3), tested locally: no-change, missing AUDIT.md, push race
- [x] Weekly heartbeat (F5)
- [x] Daily audit in the workflow (H3), manual audit in Actions passed: 15,480 listings, 0 problems
- [x] Pip cache; package install fixed (explicit packages in pyproject)
- [x] Tests workflow on push: 120 tests green in Actions
- [x] Only `GITHUB_TOKEN` (F8)
- [x] Manual first run in Actions 2026-12-09 5:44 AM ET: 13,619 jobs tracked, Dec 8 page 329 jobs, speedyapply commit-time lookup worked
- [x] vanshb03 short links resolve in Actions (L7): 2 new jobs got direct Greenhouse/Ashby links
- [x] External 15-min timer (cron-job.org -> workflow_dispatch) + daily audit timer set up 2026-12-10 1:09 AM; test runs passed
- [x] One-off fix for the Dec 9 8:26 PM to Dec 10 1:09 AM gap: 246 jobs placed by the exact commit time they were added to their source repo (213 -> Dec 9, 28 -> Dec 10, 5 unchanged); audit in Actions after: 15,490 tracked, 0 problems
- [x] Scheduled runs observed: GitHub's own cron is badly delayed for this new repo (2 runs in ~19h, one 14h late), so the external cron-job.org timer drives runs. Timer verified 2026-12-10: runs at 1:15, 1:30, 1:45 AM ET, all green; no-change runs made no commit, the 1:45 run committed 8 new jobs
- [x] Delete the `preview` branch (confirmed gone 2027-01-01)
- [x] Failed source does not stop the others (B4): seen live 2026-12-25, speedyapply answered 503 and all other sources were processed
- Moved to v2 step 3: empty-source drill (A10, G1)
- [x] L7 short links resolve, L9 audits clean
- [x] L8 unattended: no failed run from 2026-12-25 to 2027-01-01
- Moved to v2 step 3: 3 pages spot-checked (you), which closes **G6**

## v1.1 Applied tracking
- [x] `applied.py`: parse, owner-only processing, close with comment - A1 to A6, A11, A12
- [x] Applied column (☐ / ✅ undo), per-day and README counts - A7, A13, A14
- [x] CLI `applied`, `close-issues` - A8 to A10
- [x] Workflow: `issues: opened` trigger, owner-only `if`, `issues: write`, close after successful push; actionlint clean
- [x] Owner check break caught by tests; 128 tests green
- [x] First real click tested end to end on github.com (you): issue #2 -> ✅ + closed in ~20s. Note: an issue closed by hand before the bot runs counts as cancelled (#1).

## Health check 2026-12-14
- [x] Runs: 455 since Dec 10, all green; timer every 15 min, no gap > 25 min
- [x] Daily audits: 9 run, 0 problems; fresh audit 15,307 listings all tracked, 7 pages complete
- [x] "Late catches" (3) investigated: Simplify re-listed them minutes before the 6:09 AM audit with old posting dates; not misses
- [x] Integrity: no URL or source id shared by two jobs; applied marks intact (4)
- [x] Found: same posting via different URL formats (Workday case/locale/site, iCIMS domains) -> ~181 duplicate rows on day pages, ~1,180 in backlog

## v1.1.1 Job-system ID matching + duplicate merge  ->  G8 (before v1.2)
- [x] Plan, checklist, tests written (PLAN 7a, TESTS K1 to K18)
- [x] `ats_key()` for Workday, iCIMS, Greenhouse, Lever, Ashby - K1 to K12
- [x] Index ats keys alongside canonical URLs in ingest (lookup step 2) - K13
- [x] One-time merge script: keep first-seen copy, merge fields, carry applied marks, remap `meta.json`, idempotent - K14 to K17
- [x] Deliberate-break check on the key rules (e.g. drop the locale fix, merge different req ids)
- [x] Dry run on live data: report groups merged and per-day counts before/after (you review)
- [x] Apply merge, re-render, audit in Actions - K18 (2026-12-17: 1,628 merged; audit 6:05 PM ET 0 problems)
- [x] **G8**: 0 duplicate groups by job-system key; audit 0 problems; per-day counts reviewed (you)

## v1.2 Website with Applied buttons (GitHub Pages)  ->  G7
- [x] Plan, checklist, tests written (PLAN 9c, TESTS W1 to W19)
- [x] `mark` command: validate ids, batch, applied/unapply, render affected days - W1 to W6
- [x] Site data export (`site-data/index.json`, `site-data/days/*.json`), deterministic - W7, W8
- [x] Workflow: `mark` mode + `job_ids` / `action` inputs via env; mark runs outside the concurrency group with fresh-start retry loop - W11, W12
- [x] Regular runs: rebase `-X theirs` + re-render before push - W9
- [x] Race harness: mark vs regular run, 5 racing marks - W9, W10
- [x] `site/index.html`: list, search, filters, sort, token setup, Applied buttons with pending state + 3 s batching - W13 to W19
- [x] Site checks in a headless browser with mocked GitHub (no network) - W13 to W19
- [x] `pages.yml` deploy workflow; you enable Pages (Settings > Pages > Source: GitHub Actions)
- Dropped: website token. v2 uses GitHub issues, no token
- Replaced by v2 steps 4 and 5: **G7** checks (L10 to L13) are done on the new website
- Decided 2027-01-01: the Applied column is removed from this repo (v2 step 4)

# Job Radar: Build Plan (v3)

Repo: https://github.com/Krishan101/job-radar (public)

## 1. Goal

Every 15 minutes, pull job listings from 8 GitHub job-board repos and publish **one page per day** in this repo.

- One file per date: `jobs/2026-12-09.md`, containing only jobs **first seen** that day (America/New_York).
- All sources merged, no duplicates, one working apply link per job (prefer the company link over an aggregator link).
- Split by **employment type**: Internship / Full-time. The type comes from the source file itself, so no keyword guessing is needed.
- Each job shows the time it was **added** (first seen by the bot), so you can tell how fresh it is.

Not in v1: role categories (SWE / AI-ML / Data), auto-applying, non-GitHub sites, notifications. See section 13.

---

## 2. Sources (checked 2026-12-09)

| # | Source id | Repo | Read from | Format | Type |
|---|---|---|---|---|---|
| 1 | simplify-intern | SimplifyJobs/Summer2027-Internships | `.github/scripts/listings.json` (13 MB) | JSON | internship |
| 2 | simplify-newgrad | SimplifyJobs/New-Grad-Positions | `.github/scripts/listings.json` (12 MB) | JSON | full_time |
| 3 | vansh-intern | vanshb03/Summer2027-Internships | `.github/scripts/listings.json` (2.5 MB) | JSON (Simplify schema) | internship |
| 4 | vansh-newgrad | vanshb03/New-Grad-2027 | `.github/scripts/listings.json` (1.2 MB) | JSON (Simplify schema) | full_time |
| 5 | speedy-swe | speedyapply/2027-SWE-College-Jobs | `README.md`, `NEW_GRAD_USA.md` | HTML-in-markdown | per file |
| 6 | speedy-ai | speedyapply/2027-AI-College-Jobs | `README.md`, `NEW_GRAD_USA.md` | HTML-in-markdown | per file |
| 7 | jobright-swe-intern | jobright-ai/2026-Software-Engineer-Internship | `README.md` | markdown | internship |
| 8 | jobright-swe-newgrad | jobright-ai/2026-Software-Engineer-New-Grad | `README.md` | markdown | full_time |

**Dropped:** jobright-ai/2026-Engineering-New-Grad (~1,600 rows/day, 95% non-tech: technicians, inspectors) and jobright-ai/2026-Data-Analysis-New-Grad (mostly non-tech: data collectors, research assistants). Without category filtering they would flood the pages.

Expected volume after dedupe: roughly 200-400 new jobs per weekday. Live seed on 2026-12-09: 15,507 rows -> 13,487 unique jobs, 10.7 MB state.

### 2.1 JSON sources (Simplify, vanshb03)

Fields: `id` (UUID, stable), `company_name`, `title`, `locations` (list), `url`, `active`, `is_visible`, `date_posted` (epoch), `sponsorship`.

- Keep only `active == true and is_visible == true`.
- The JSON holds more than the source README shows (Simplify intern: 5,065 active vs ~1,250 in its README, because the README only lists Summer 2027 terms posted since May 2026 plus recent off-season roles). Older active listings only matter on the seed run and land in `jobs/backlog.md`; daily pages only get newly appearing jobs.
- Native key: `<repo owner>:<uuid>`, e.g. `simplifyjobs:9f19...`, `vanshb03:c72a...`.
- Simplify URLs are direct company/ATS links with some noise params (`embed`, `mobile`, `needsRedirect`, `icims`, `ats`, `lang`).
- **vanshb03 URLs are short links** (`https://go.vansh.nyc/1VF`). Each **new** vanshb03 job is resolved once (HEAD, follow redirects, 10s timeout) and the result cached in state. On failure the job is treated as aggregator-only for dedupe. Must be verified in Actions (the build sandbox cannot reach that host).

### 2.2 speedyapply

- `README.md` = USA internships, `NEW_GRAD_USA.md` = USA new grad. INTL files are not read in v1.
- Three tables per file (FAANG+, Quant, Other) between `<!-- TABLE_*_START -->` / `<!-- TABLE_*_END -->` markers. A table can be empty (today: SWE intern Quant).
- Column sets differ per table (Other has no Salary column). Map columns by header name per table.
- Company: `<a href="..."><strong>Name</strong></a>`. Apply: `<a href="URL"><img ... alt="Apply"></a>` (direct link).
- The file header's "N available" is 10-25% higher than the rows actually listed (tables stop at 119 days). We count rows present in the file.
- No native id; the canonical URL is the identity.

### 2.3 jobright

- One table: `Company | Job Title | Location | Work Model | Date Posted`.
- Company `**[Name](site)**`, or `↳` = same company as the row above.
- Title link `https://jobright.ai/jobs/info/<24-hex id>?utm_...` is an **aggregator** link; the 24-hex id is the native id.
- Some titles carry noise (`... Job Details / L3HHCM20`). Cleaned for display and dedupe.

### 2.4 Overlap (measured)

686 speedyapply rows share a canonical URL with a Simplify listing, but only 514 match on exact company + title, so titles differ across sources. URL is the main dedupe signal; company + title is a fallback for jobright's aggregator links.

---

## 3. Architecture

```
GitHub Actions (cron 2,17,32,47 * * * *)  + workflow_dispatch
  1 Fetch      raw.githubusercontent.com/<repo>/HEAD/<path>, If-None-Match ETag -> 304 = skip source
  2 Adapt      per-source adapter -> rows (simplify_json | speedyapply_md | jobright_md)
  3 Normalize  clean text, canonical URL, native id, resolve vansh short links (new jobs only)
  4 Dedupe     native key -> canonical URL -> fuzzy key (windowed); merge sources
  5 Store      data/jobs/YYYY-MM.json shards + data/meta.json
  6 Render     jobs/<day>.md for changed days + README.md index
  7 Commit     only if a file changed
```

`data/` is the source of truth; pages are generated from it and can be rebuilt any time (`render --all`).

---

## 4. Repo layout

```
.github/workflows/job-radar.yml
config.yaml
job_radar/
  fetch.py  adapters/{simplify_json,speedyapply_md,jobright_md}.py
  normalize.py  dedupe.py  state.py  render.py  main.py
tests/
  fixtures/sources/    trimmed real snapshots, one folder per source + expected_counts.json
  fixtures/cases/      hand-written edge cases
  golden/              expected rendered pages
  test_*.py
data/jobs/2026-12.json   state shards by first_seen month
data/meta.json           per source: etag, last row count, last success
jobs/2026-12-09.md       daily pages
jobs/backlog.md          everything seen on the seed run
README.md                index (generated)
docs/PLAN.md  docs/CHECKLIST.md  docs/TESTS.md
```

---

## 5. Config (`config.yaml`)

```yaml
timezone: America/New_York
start_date: 2026-12-08
fuzzy_window_days: 7
exclude_title_keywords: []   # optional, e.g. ["senior", "staff", "principal"]

sources:
  - {id: simplify-intern,  repo: SimplifyJobs/Summer2027-Internships, adapter: simplify_json,
     path: .github/scripts/listings.json, type: internship}
  - {id: simplify-newgrad, repo: SimplifyJobs/New-Grad-Positions, adapter: simplify_json,
     path: .github/scripts/listings.json, type: full_time}
  - {id: vansh-intern,  repo: vanshb03/Summer2027-Internships, adapter: simplify_json,
     path: .github/scripts/listings.json, type: internship, resolve_short_links: true}
  - {id: vansh-newgrad, repo: vanshb03/New-Grad-2027, adapter: simplify_json,
     path: .github/scripts/listings.json, type: full_time, resolve_short_links: true}
  - {id: speedy-swe, repo: speedyapply/2027-SWE-College-Jobs, adapter: speedyapply_md,
     files: {README.md: internship, NEW_GRAD_USA.md: full_time}}
  - {id: speedy-ai, repo: speedyapply/2027-AI-College-Jobs, adapter: speedyapply_md,
     files: {README.md: internship, NEW_GRAD_USA.md: full_time}}
  - {id: jobright-swe-intern,  repo: jobright-ai/2026-Software-Engineer-Internship, adapter: jobright_md,
     path: README.md, type: internship}
  - {id: jobright-swe-newgrad, repo: jobright-ai/2026-Software-Engineer-New-Grad, adapter: jobright_md,
     path: README.md, type: full_time}
```

---

## 6. Data model (one job)

```json
{
  "id": "j_8f3a1c2b9d04",
  "company": "Anduril Industries",
  "title": "2027 Firmware Engineer Intern",
  "locations": ["Costa Mesa, CA, United States"],
  "type": "internship",
  "apply_url": "https://...",
  "urls": ["https://jobright.ai/jobs/info/6aceb5084391691a335ae4db"],
  "native_keys": ["jobright:6aceb5084391691a335ae4db"],
  "fuzzy_key": "anduril|2027 firmware engineer intern",
  "sources": ["jobright-swe-intern"],
  "extra": {"work_model": "On Site", "salary": null, "sponsorship": null, "posted_raw": "Dec 08"},
  "first_seen": "2026-12-09T08:47:00-05:00",
  "day": "2026-12-09",
  "last_seen_day": "2026-12-09"
}
```

- `id` is set once at first sighting and never changes.
- `type` comes from the first source that saw the job. If a later source disagrees, keep the first value (rare; logged).
- `day` never changes. `last_seen_day` is date-only, so it changes at most once per job per day.
- `apply_url` priority: direct company/ATS link > resolved short link > aggregator link.
- `extra` keeps fields not shown in v1 so they can be added to the table later.

---

## 7. Dedupe

For each incoming row, in order:

1. **Native key**: `simplifyjobs:<uuid>`, `vanshb03:<uuid>`, `jobright:<24-hex>` (speedyapply has none; its URL is used in step 2). Same key = same job.
2. **Canonical URL** (any URL the job ever had): lowercase host, strip `www.`, drop fragment and trailing slash, drop tracking/noise params (`utm_*`, `ref`, `source`, `src`, `gh_src`, `lever-source`, `embed`, `mobile`, `needsRedirect`, `icims`, `ats`, `lang`, `nl`, `fr`, `oga`, `cid`), keep the rest (`gh_jid`, `jobId`, `id`, `token`...). Same canonical URL = same job.
3. **Fuzzy key**, only if at least one side has only aggregator URLs (jobright or unresolved short link). Two jobs with different direct URLs are always different jobs (e.g. two Amazon "Software Engineering Intern" reqs, ids 10621265 and 10621266).
   - Key: `normalize(company) | normalize(title)` (lowercase, strip punctuation/emoji, drop `Inc/LLC/Corp/Ltd`, drop season/year tokens like `summer 2027`, drop `Job Details / XXXX`).
   - Also requires location overlap (same city, or one side has no location).
   - Only within `fuzzy_window_days` (7) of the existing job's `last_seen_day`.
   - Only if exactly **one** job matches. Two or more candidates (e.g. Microsoft has many "Software Engineer, Redmond" reqs) -> treat as new: a duplicate is better than a hidden job. Measured: 118 such cases on live data.

On a match: add source, URLs and native keys, update `last_seen_day`, upgrade `apply_url` if better. Never a second row, never a new day.

A file that answers 304 still counts as seen: the job ids from its last successful parse (kept in `meta.json`) get today's `last_seen_day`.

Short links are resolved only on normal runs (not the seed), at most 200 per run.

Rows whose title matches `exclude_title_keywords` (word boundary, case-insensitive) are skipped and counted.

---

### 7a. Job-system ID matching (v1.1.1)

**Problem found in the 2026-12-14 health check:** the same posting reaches us through differently formatted links, so rule 3 ("different direct links = different jobs") keeps them apart. About 181 duplicate rows on day pages (~8% of 2,277) and ~1,180 in the backlog. Examples:
- Workday: letter case and locale (`/en-US/`, `/en-us/`, none), site name case (`TrimbleCareers` / `trimblecareers`), `wdN.myworkdaysite.com/recruiting/<tenant>/...` vs `<tenant>.wdN.myworkdayjobs.com/...`, reposting suffix `_R8567` / `_R8567-1`.
- iCIMS: `careers-<co>.icims.com/jobs/<id>/<slug>/job` vs `<co>.jibeapply.com/jobs/<id>?icims=1` vs the company's own domain `/jobs/<id>?icims=1`.

**Fix:** derive a job-system key from each URL and index it like a canonical URL (lookup step 2), so variants match:
- Workday: `workday:<tenant>:<req id>` (tenant from the host or `/recruiting/<tenant>/`; req id = the `_<ID>` at the end of the path, lowercased, trailing `-<n>` repost suffix dropped).
- iCIMS (`*.icims.com`, `*.jibeapply.com`, or `?icims=` on any host): `icims:<normalized company>:<job number>` (company included because custom domains don't name the tenant).
- Greenhouse (`gh_jid=` or `*greenhouse.io/.../jobs/<id>`): `greenhouse:<id>`.
- Lever / Ashby: `lever:<uuid>` / `ashbyhq:<uuid>`.
- No key for unknown systems (existing rules apply). Different IDs never match (Amazon's separate reqs stay separate).

**One-time merge of existing duplicates:** group stored jobs by shared key; keep the copy first seen (its day, Added time and id stay), merge sources, URLs, native keys and canonical URLs into it, best apply link wins; drop the others. If any copy was marked applied, the kept job is applied. Remap ids in `meta.json`. Idempotent. Afterwards re-render and audit.

## 8. Output format

### 8.1 Daily page `jobs/2026-12-09.md`

```markdown
# Jobs: Wed, 2026-12-09

**312 new** | Internships 140 | Full-time 172 | Latest added 2:07 PM ET
[Index](../README.md) | [Previous day](2026-12-08.md)

## Internships (140)

| Company | Role | Location | Added | Apply |
|---|---|---|---|---|
| Pinterest | Software Engineer Intern - AI Enablement | San Francisco, CA | 2:07 PM | [Apply](https://...) |
| Anduril Industries | 2027 Firmware Engineer Intern | Costa Mesa, CA | 8:47 AM | [Apply](https://...) |

## Full-time (172)

| Company | Role | Location | Added | Apply |
|---|---|---|---|---|
...
```

- Header shows "Latest added", not "Updated": an "Updated" time would change the file every run and cause a commit every 15 minutes.
- **Added**: time the bot first saw the job (ET), or `-` for backfilled jobs whose source gives only a date. This is when it appeared in a source repo, not when the company posted it. Rows sorted newest first, then company A-Z.
- Internships and Full-time are collapsible `<details open>` blocks (open by default).
- **Added** uses a non-breaking space (`2:07&nbsp;PM`) so it never wraps and the column keeps its width.
- **Location**: first location, then `+N` if there are more. Long `, United States` suffixes trimmed.
- **Role**: cleaned title, markdown-escaped.
- Empty sections omitted. Pages over 1,000 rows split into `-part2.md` (guard only).

### 8.2 Index `README.md`

```markdown
# Job Radar
New internship and new-grad postings, collected every 15 minutes. One page per day (ET).

| Date | New | Internships | Full-time |
|---|---|---|---|
| [2026-12-09](jobs/2026-12-09.md) | 312 | 140 | 172 |
```
Newest first, with the count of tracked older listings and the source list.

---

## 9. Edge cases

### A. Source / parsing
- **A1** Three formats: JSON, HTML-in-markdown, markdown. One adapter each.
- **A2** jobright `↳` rows inherit the company from the row above.
- **A3** speedyapply: 3 tables per file, 2 files per repo, tables may be empty.
- **A4** Column sets differ per table; map by header name.
- **A5** JSON `active == false` or `is_visible == false` -> skip.
- **A6** Multiple locations: list (JSON) or `+N` suffix (speedyapply).
- **A7** Relative or non-http apply links -> reject row with a warning.
- **A8** `|`, `[`, `]`, backticks, `<`, newlines in cells -> escape on render.
- **A9** Large JSON (13 MB) over raw is fine. Validate: JSON parses; markdown contains its markers/header.
- **A10** Sanity check: 0 rows, or a drop of more than 80% vs last run -> source treated as failed this run, warning.
- **A11** Title noise (`Job Details / XXXX`) removed.
- **A12** vanshb03 short links resolved once for new jobs, cached; failure -> aggregator-only. The short link itself is a working apply link (it redirects to the application page), so it is shown when no direct link is known. Resolution only improves dedupe and prefers direct links.

### B. Network
- **B1** Default branch differs (dev/main/master): `HEAD` in the raw URL (verified).
- **B2** 404 / repo gone: per-source error, continue.
- **B3** 429 / 5xx: 3 tries with backoff (2s, 8s, 30s).
- **B4** One source failing never fails the run; exit non-zero only if all fail.
- **B5** Timeouts: 30s, 60s for the large JSON files.
- **B6** ETag per source; 304 -> unchanged, skip parse. The ETag is saved only after that source's rows are written to state; otherwise a failed parse would be skipped by the next run's 304.

### C. Dedupe / state
- **C1** Same job in several sources -> merged (URL or fuzzy key).
- **C2** Same job re-added with a new aggregator URL within 7 days -> duplicate.
- **C3** Same company + title, different direct URLs -> two jobs.
- **C4** Job gone and back within 7 days -> not re-logged; native key or URL match suppresses it at any time.
- **C5** Same company + title, different cities -> two jobs.
- **C6** State growth ~3-6 MB/month in monthly shards.
- **C7** First run (seed), starting from `start_date` (2026-12-08):
  - Every current listing is recorded, so none can show up as "new" later.
  - Listings whose source posted date is on/after `start_date` go on that day's page. Simplify/vanshb03 give an exact timestamp (Added shows the time); jobright gives a date ("Dec 08") and speedyapply an age ("1d") (Added shows `-`).
  - speedyapply ages are relative to when their file was generated, so they are measured from the file's last commit time (GitHub API, first run only). If that lookup fails, speedyapply-only rows are not placed.
  - Older listings get `day: "backlog"`: tracked, not rendered. The index shows their count.
  - Live result on 2026-12-09: Dec 8 page 331 jobs, 13,310 older listings tracked.

### E. Time
- **E1** Day boundary in America/New_York (`zoneinfo`).
- **E2** DST via `zoneinfo`, never fixed offsets.
- **E3** Source posted dates stored raw in `extra`; used for placement only on the first run (C7), never afterwards.
- **E4** Pages fully regenerated from state for each changed day.

### F. Actions / Git
- **F1** `concurrency: job-radar`, no cancel-in-progress.
- **F2** Push rejected -> `git pull --rebase`, push again once.
- **F3** No file changes -> no commit.
- **F4** Page split guard at 1,000 rows.
- **F5** Public repo: schedules stop after 60 days without activity -> weekly heartbeat commit.
- **F6** Scheduled runs can be late or dropped; off-peak minutes `2,17,32,47`; nothing depends on exact timing. In practice GitHub's cron barely fired for this new repo, so an **external timer (cron-job.org)** calls the `workflow_dispatch` API every 15 min (and daily at 6:09 AM with `mode: audit`), using a fine-grained token limited to this repo with Actions read/write. The token lives only in cron-job.org. GitHub's own schedule stays on as a backup; the concurrency group keeps runs from overlapping and duplicate runs commit nothing.
- **F7** Public repo: standard runners free.
- **F8** Only `GITHUB_TOKEN`.

### G. Safety
- **G1** Atomic writes (temp + `os.replace`); state written once, after all sources are processed.
- **G2** Seeded before but state missing/corrupt -> abort, never re-seed silently.
- **G3** One summary line per source: status, rows, new, merged, skipped, errors.
- **G4** Kill switch: more than 2,000 new jobs in one normal run -> abort without writing.

### H. Completeness checks ("no job missed")
Every run reads each source's **full** list (never a delta), so a skipped cron run or a failed source is caught up by the next successful run. On top of that, three automatic checks prove nothing was lost:
- **H1 Collection check (every run):** every parsed row ends up as exactly one of new / merged / skipped, and every non-skipped row is findable in state by its native key or canonical URL. Mismatch -> run aborted, nothing written.
- **H2 Page check (every run):** every rendered day page has exactly as many rows as jobs stored for that day, and every job's apply link appears on it. Mismatch -> run fails.
- **H3 Daily audit (`python -m job_radar audit`):** a full run that re-reads every source from scratch (no 304 shortcuts), so H1 proves every current listing is tracked, then re-renders and H2-checks every day page. Fetch and check use the same downloaded data, so there is no timing gap. A listing that an earlier run somehow missed is added now (self-healing) and reported as a **late catch** (source date older than 1 day). Results go to `AUDIT.md`. Any problem (failed check or failed source) -> exit 1.
A failed run shows a red X in Actions and GitHub emails the repo owner about failed scheduled runs.

---

## 9a. Applied tracking (v1.1)

- Each row has an **Applied** column: ☐ links to a prefilled new issue titled `applied: <job id> | Company - Role`. Submitting it triggers the workflow, which records the job in `data/applied.json`, re-renders that day (☐ -> ✅), updates "Applied N" on the day page and the README (total + per-day column), then closes the issue with a comment.
- ✅ links to an `unapply:` issue (undo).
- **Security (public repo):** the job-level `if` only runs for issues opened by the repo owner; the Python side checks the author again. Issue text is never interpolated into shell commands; titles are parsed with a strict regex.
- Issues are closed only after the commit is pushed. If an issue-triggered run is dropped (GitHub cancels a pending run when a newer one queues in the same concurrency group), the next scheduled run processes all open applied issues anyway.
- Enabled by `site_repo` in `config.yaml`.

## 9c. Website with Applied buttons (v1.2)

**Goal:** a GitHub Pages site (`https://krishan101.github.io/job-radar/`) with one-click Applied buttons, search, filters and sorting. Replaces the two-step issue links (no issue page, no "potential duplicates", no emails). The Markdown day pages stay.

**How it works**
- **Static site** in `site/` (one `index.html`, plain JS, no build step). Deployed by a `pages.yml` workflow when `site/**` changes. The site is deployed rarely; the **data is fetched live** from `raw.githubusercontent.com` (served with CORS), so new jobs show up without redeploying.
- **Data for the site:** every render also writes `site-data/index.json` (days + counts) and `site-data/days/<day>.json` (compact: id, company, title, locations, type, added, apply_url). Deterministic output, so unchanged days cause no commit. Applied state is read from `data/applied.json`.
- **Applied button:** sends `workflow_dispatch` with inputs `mode=mark`, `job_ids` (comma-separated), `action` (`applied` / `unapply`). The workflow runs `python -m job_radar mark ...`, which updates `data/applied.json` and re-renders the affected day pages.
- **Token:** a fine-grained token limited to job-radar with **Actions: Read and write**, pasted once per browser and kept only in that browser's `localStorage`. Never in the repo or the page. Without it the site is read-only. Note: all GitHub Pages sites of one account share the `krishan101.github.io` origin, so another Pages site of this account could read the token; keep the token's scope minimal.
- **UI:** a click shows "pending" at once (stored locally), batches clicks made within 3 seconds into one request, and turns into ✅ when `data/applied.json` confirms it (raw files can be cached up to ~5 min). If the request fails, the button reverts and shows the error.

**No lost clicks (concurrency)**
- GitHub drops *pending* runs in a concurrency group when a newer one queues, so 5 quick clicks through the shared `job-radar` group could lose 3. Therefore **mark runs do not use the concurrency group**.
- Each mark run: fetch latest `main`, apply its ids to `applied.json`, render, commit, push; on rejection start over from the new `main` (up to 5 tries). Each try starts from fresh data, so marks never overwrite each other.
- Regular runs (which do use the group) push with `git pull --rebase -X theirs` and then **re-render** before pushing, because pages are derived from data: a page conflict is resolved by regenerating it. Data files never overlap (`applied.json` vs job shards).

**Security**
- `workflow_dispatch` needs write access, so only the token owner can mark jobs.
- Workflow inputs reach Python via environment variables, never `${{ inputs.* }}` inside `run:` scripts (no shell injection). Job ids are validated against `j_[0-9a-f]{12}(_\d+)?`; anything else is rejected.
- The site renders all job text with `textContent`, never `innerHTML` (a job title can't inject script).

## 9b. Command line

```
python -m job_radar run --seed     # first run only: a plain `run` never seeds
python -m job_radar run            # every 15 min; refuses to start without stored data
python -m job_radar audit          # daily full audit, writes AUDIT.md
python -m job_radar render         # rebuild every page from data/
python -m job_radar applied        # process open applied/unapply issues (owner only)
python -m job_radar close-issues   # comment on + close the issues processed this run
python -m job_radar mark --ids j_..,j_.. --action applied|unapply   # website buttons (workflow mode=mark)
add --dry-run to work on a temporary copy, --root DIR for another checkout
```

| Exit | Meaning | In Actions |
|---|---|---|
| 0 | OK (one failed source still counts as OK, it is retried next run) | green |
| 1 | Aborted, check failed, every source failed, or audit found problems | red X + email |
| 2 | Config error | red X + email |

In Actions the run summary is also written to the job summary page.

## 10. Milestones and review gates

| Gate | After | Pass criteria |
|---|---|---|
| **G0 Plan** | This document | Approved, repo created, docs in repo **(you)** |
| **G1 Fetch** | M1 Foundation | All 8 sources fetched live; immediate refetch returns 304; fake repo 404 isolated |
| **G2 Parse** | M2 Adapters | Every fixture parses to its exact expected count; live counts within 5% of the sources' own totals |
| **G3 Dedupe/State** | M3 | Dedupe and state tests green; live seed merges the speedyapply/Simplify overlap (~690); rerun adds 0 |
| **G4 Render** | M4 | Render tests green; a sample page looks right on github.com **(you)** |
| **G5 Dry run** | M5 local | Seed + 2 live runs locally: second adds 0, no diff |
| **G6 Go-live** | M6 Actions | vansh short links resolve in Actions (or fall back cleanly); 48h unattended, no failed runs or empty commits; daily audit shows 0 missing; 3 pages spot-checked **(you)** |

---

## 11. Decisions

| Question | Decision |
|---|---|
| Sources | 8 (jobright Engineering + Data-Analysis dropped) |
| Repo | Krishan101/job-radar, public |
| Schedule | Every 15 min (`2,17,32,47 * * * *`) |
| Timezone | America/New_York |
| Split | Internship / Full-time only (from source) |
| Table | Company, Role, Location, Added, Apply |
| Sort | Newest first |
| First run | Backfill day pages from 2026-12-08 using source posted dates; older listings tracked, not shown |
| `last_seen` | Kept, date-only |
| International listings | Off |

---

## 12. Measured facts for v2 categories (kept for later)

- Word-boundary keyword `software engineer` misses "Software Engineering Intern". Use stems (`engineer\w*`) or bare `software`.
- Bare `ai` matches "AI Trainer" gigs and sales roles; `research scientist` matches biology labs. Use `ai (engineer|research|software|platform|...)\w*`, `ai/ml`.
- With those fixes, 87% of jobright SWE intern titles classify as SWE (was 29%).

## 13. Later (not v1)

- Role categories (SWE / AI-ML / Data) with sub-sections, using section 12
- Optional Posted column (source's own date)
- Mark jobs closed when gone from all sources
- Daily digest (email / Telegram / Slack)
- INTL listings, location filter
- Website UI polish: make the v1.2 site look nice (visual design, layout, typography, mobile cards). Requested 2026-12-18; not started.

# Job Radar: Log

What was done, when, and why. Newest first. Times are US Eastern.
Built by Claude, directed and approved by Krishan. Entries before 2027-01-01 were written afterwards from commit messages, CHECKLIST, PLAN and the Actions history.
The bot's own commits (`RUN: ...`, `# Audit: ...`) are not listed. They only update job data.

Other docs: [CHECKLIST](CHECKLIST.md) is what is left to do, [PLAN](PLAN.md) is the design, [TESTS](TESTS.md) is the test spec.

## 2027-01-02: step 7 (review of the whole repo)

- **Sources.** An independent reader compared all 8 sources with the stored jobs: 16,870 listings, 0 missing. About 430 Simplify jobs had looked late. 169 were checked against Simplify's own history: none was missed.
- **Board pages.** The pages people see on GitHub were compared as well: every open job is stored.
- **Fixed: 67 tech jobs were hidden by mistake**, such as "PDK Engineer Intern" and "GTM Engineer". The title rules now know them. All hidden titles and places were read through; no other mistakes found.
- **New daily check.** `scripts/check_sources.py` runs after the daily audit and GitHub sends an email if a job is missing. Tried by deleting 3 stored jobs: it found all 3.
- **Same data everywhere.** 19,313 stored jobs = 11,719 from before Dec 8 + 5,785 shown + 1,809 hidden (5,852 and 1,742 after the fix above). Pages, README and website files agree.
- **Decided once.** Season, software or hardware, and which openings share a row are now decided here (`labels.py`) and sent to the website. Before, the website had its own rules, which gave 5 more rows than the pages.
- **Fixed.** A US location now comes first. 20 jobs showed a foreign city although they also have a US one.
- **Split.** `render.py` became `pages.py` (Markdown), `feed.py` (website files) and `render.py` (writes them).
- **Removed.** Two settings nobody used, the old title exclusion, a second command line in `fetch.py`, three one-time scripts, the weekly heartbeat (the daily audit does its job) and empty placeholder files.
- **Added.** New README, PLAN and TESTS.
- **How it was checked.** 317 tests green. All job rows identical except the 20 locations. 150 rounds of damaged job data. Live audit on a copy: 16,865 listings, 0 problems.

## 2027-01-02: new README

- **Graph (chosen by Krishan out of three).** One bar per day with its number of new jobs, last 14 days, drawn by `job_radar/chart.py` after every run. It follows GitHub's light or dark mode, and a click opens the website. The newest day is lighter, because it is still filling up. A line graph was tried first and replaced.
- **Shorter.** No folder list, sources as a list instead of a table. The table of days shows 7 days, older days open with a click. The counts of the last 7 full days are at the top.

## 2027-01-02: second code check with tools

- **Checked.** Unused code (vulture, ruff), copied code (pylint, jscpd) and which lines the tests run (96%).
- **Result.** No unused or copied function in the code. Removed: unused imports in tests. Added: a test for the short-link lookup, which had none.
- **Done by Krishan.** Old website turned off, 3 day pages compared with the job boards.

## 2027-01-02: seasons

- **Added.** The season (such as "Summer 2027") is read from Simplify and vanshb03 and sent to the website for its season filter. 7,526 stored jobs got theirs in a one-time update.

## 2027-01-01: v2 step 4 (two repos)

- **Decided (Krishan).** Website repo name `job-tracker`. Statuses: Applied, Interviewing, Offer, Rejected.
- **Changed 2027-01-02 (Krishan).** A status is saved in the browser as soon as it is picked, with backup and restore. Saving through GitHub issues was built, then removed the same day.
- **Planned (Krishan).** Firebase for automatic sync and private statuses is the last step, after the website works and its design is finished.
- **Live 2027-01-02.** [job-tracker](https://github.com/Krishan101/job-tracker) pushed, site at https://krishan101.github.io/job-tracker/. It has its own docs; the website steps of the checklist moved there.
- **Removed from `job-radar` 2027-01-02.** Website, Applied column, issue handling, `mark` workflow, `data/applied.json`, and the one-time script `rebuild_dedupe.py`. The README now links to the tracker.
- **How it was checked.** 270 tests green, `site-data/` came out identical, live audit on a copy: 16,879 listings, 0 problems.

## 2027-01-01: v2 step 3 (new dedupe)

| Time | Commit | Change |
|---|---|---|
| 20:12 | `5bbfb29` | New matching in `job_radar/dedupe.py`, based on the company's job id in the apply link (99% of company links have one). Old code removed: `merge.py`, the 5-system id rules, the 7-day title rule |
| 20:24 | `64e065c` | Stored duplicates cleaned up with `scripts/rebuild_dedupe.py`, all pages rebuilt |

- **Result.** 669 stored repeats merged (334 by job id, 335 by title). Pages went from 6,033 rows to about 5,650.
- **Rules.** Company link first, then the vanshb03 short link, then Jobright. A Jobright job without a company link is matched by company, title, season and city within 30 days. Different job ids with the same title, city and day share one row, such as "(3 openings)".
- **Old bug fixed.** 11 Oracle jobs had been stored as one, because the job number sits after the `#` in the link.
- **Found by trying to break it, all fixed.** Summer and Fall versions merged; C++ and C# looked the same; same city name in two states; Jobright openings listed side by side merged; one malformed link stopped the whole run; jobs sharing one general careers page merged. The USA filter also missed "Toronto, ON" and "Remote - Canada".
- **Held up.** All Jobright jobs reposted with new ids, two sources down, garbage pages, broken rows, an empty source.
- **Known limits.** One job posted by two sister companies can appear twice until a link connects them (1 case in about 19,300). Jobright copies listed side by side can leave one extra row when the company link arrives later.
- **How it was checked.** 297 tests green. Audit at 8:24 PM: 16,891 listings re-read, 0 problems.

## 2027-01-01: v2 step 2 (tech jobs in the USA only)

| Time | Commit | Change |
|---|---|---|
| 19:42 | `4dacb97` | Only tech roles in the USA are shown. Rules are in `job_radar/relevance.py` and read the job title and locations |
| 19:42 | `f69c51f` | All pages back to Dec 8 and the website data rebuilt with the filter |

- **Result.** 7,855 listed jobs became 6,032. Hidden: 947 outside the USA, 450 unwanted roles, 341 with no tech word in the title, 85 in non-tech teams.
- **Nothing is deleted.** Hidden jobs stay in `data/` and are listed with the reason in `jobs/hidden.csv`. Jobs marked as applied are never hidden.
- **Decisions by Krishan.** Business analysts stay. Unclear titles such as "Engineering Intern" stay. General quality assurance is hidden. Hardware roles stay, with a software / hardware filter on the new website. USA only.
- **How it was checked.** Trial runs reviewed before applying; 256 tests green. Audit at 7:43 PM: 16,890 listings re-read, 0 problems, 1 late catch (an old listing Simplify re-added).

## 2027-01-01: v2 planned, step 1 (cleanup)

| Time | Commit | Change |
|---|---|---|
| 18:59 | `396c82b` | Audit: a short source outage (timeout, HTTP 429, 5xx) is now a warning. A missing source, a changed format, a failed check or all sources down still fail. GitHub's duplicate daily audit schedule removed |
| 19:11 | `9f839ab` | Checklist: old open items and the v2 plan merged into one list |
| 19:16 | `8b6e7f5` | This log added |

- **Review of the whole repo.** Pipeline healthy: 2 failed runs out of 2,320, 7,851 jobs on 25 day pages, all pages match the stored data. Main problems: non-tech jobs on the pages, some duplicates left, closed jobs still listed, website draws every job at once, browser tests skipped on GitHub.
- **Failed runs explained.** Dec 16: a queued run started from an old commit and its push was rejected (already fixed on Dec 17). Dec 25: a speedyapply file answered HTTP 503 during an audit (fixed today).
- **Decisions.** Two public repos: this one collects and posts jobs, a second one holds the website and application tracker. GitHub only, free, no API key. Status updates through GitHub issues, owner only. Status saving stays in one file so Firebase or Cloudflare can replace it later.
- **Checked after the push.** 168 tests green locally, including browser tests; the GitHub test run is green too but still skips the browser tests (step 6). Audit at 7:14 PM: 16,886 listings re-read, 0 problems. Next regular run green.
- **Step 1 finished.** Krishan deleted the merged branch `v1.1.1-ats-dedupe` and the unused tokens `job-radar-site` and `colab-access`. Only `main` is left. The website's Applied buttons cannot be used until the new tracker (step 4); the ☐ links on the daily pages still work.

## 2026-12-25: failed audit run

- The 12:38 PM audit failed because one speedyapply file answered HTTP 503. All other sources were processed and the next audit was clean. No code change that day.

## 2026-12-18: plan update

| Time | Commit | Change |
|---|---|---|
| 18:26 | `901e604` | Website UI polish added to the plan, not started |

## 2026-12-17: v1.1.1 (duplicate merge) and v1.2 (website)

| Time | Commit | Change |
|---|---|---|
| 18:02 | `74190d2` | Matching by job-system id (Workday, iCIMS, Greenhouse, Lever, Ashby) and a one-time merge script, built on a branch |
| 18:05 | `1b76ece` | Branch `v1.1.1-ats-dedupe` merged into `main` |
| 18:05 | `72e9200` | Merge applied after a reviewed dry run: 1,628 duplicate jobs merged, pages re-rendered |
| 18:08 | `71f5068` | Checklist: v1.1.1 done, G8 passed (audit at 6:05 PM, 0 problems) |
| 18:21 | `73d93a3` | Website with search, filters, sorting and Applied buttons; `mark` command; GitHub Pages deploy; runs now start from the latest `main` |
| 18:21 | `efaebae` | First full export of website data |

- The first Pages deploy failed. The site was live when checked on 2027-01-01.

## 2026-12-16: failed run

- Run #677 at 5:00 PM failed while pushing. No data was lost. The cause was fixed the next day in `73d93a3`.

## 2026-12-14: health check

| Time | Commit | Change |
|---|---|---|
| 13:30 | `81234f3` | Health check results and the v1.1.1 plan |

- 455 runs since Dec 10, all green; 9 audits, 0 problems.
- Found the same job listed under different link formats: about 181 duplicate rows on day pages and about 1,180 in the backlog.

## 2026-12-10: external timer

| Time | Commit | Change |
|---|---|---|
| 01:18 | `d486c02` | 58 catch-up jobs moved from the Dec 10 page to Dec 9 |
| 01:23 | `6eef59d` | 246 catch-up jobs placed by the exact time they were added to their source repo |
| 01:24 | `5a1ec16` | Checklist: external timer and gap fix |
| 01:53 | `50edf77` | Docs: external timer verified |
| 01:57 | `dd23350`, `6d3ca71` | Plan, checklist and tests for v1.2 written |

- GitHub's own schedule ran only twice in about 19 hours, so cron-job.org now starts a run every 15 minutes and an audit at 6:09 AM.

## 2026-12-09: project start, v1 and v1.1

| Time | Commit | Change |
|---|---|---|
| 05:07 | `371c9ca` | Plan, checklist, test spec, config and real sample files from the 8 sources |
| 05:10 | `475525a` | M1: config and download with retries; one failing source does not stop the rest |
| 05:13 | `4c77c39` | M2: parsers for the 3 source formats |
| 05:20 | `c3adaed` | M3: text cleaning, dedupe, stored data, main pipeline |
| 05:23 | `66c6eb3` | Check that every listing read is accounted for |
| 05:27 | `3b3c634` | M4: one page per day, index page, page completeness check, backfill from Dec 8 |
| 05:28 | `59d9918` | Docs for the backfill |
| 05:33 | `4eca908` | Collapsible sections, Added column no longer wraps |
| 05:37 | `94d72e4` | M5: command line, dry run, daily audit |
| 05:43 | `2dd4d07` | M6: GitHub Actions for runs, audit and tests |
| 05:44 | `3697453` | First live run: 13,619 jobs tracked |
| 05:55 | `bb70535` | Checklist: first run and audit passed on GitHub |
| 06:07 | `ce7c262`, `cdeca8b` | v1.1: applied tracking through GitHub issues, Applied column on the pages |
| 06:25 | `bed379f` | Applied tracking tested end to end with a real click |
| 06:42 | `86ebc62` | Short-link lookup verified on GitHub |

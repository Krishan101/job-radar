# Job Radar: Checklist

What is left to do. Each item is in one place only. How things work is in [PLAN](PLAN.md), what was done and when is in [LOG](LOG.md).
The first version (Dec 9 to 18) is finished. Its checklist is in the [file history](https://github.com/Krishan101/job-radar/blob/d6ca942/docs/CHECKLIST.md).

## Step 1. Cleanup
- [x] Audit: temporary source outages (timeout, 429, 5xx) are warnings; real problems still fail. 168 tests green locally
- [x] Duplicate daily audit schedule removed from the workflow (cron-job.org keeps the 6:09 AM one)
- [x] Pushed to `main`, tests green in Actions
- [x] Next run and a manual audit pass (16,886 listings, 0 problems)
- [x] Merged branch `v1.1.1-ats-dedupe` deleted
- [x] Unused tokens `job-radar-site` and `colab-access` deleted (you)

## Step 2. Tech jobs in the USA only
- [x] Definition of "tech" confirmed (you): business analysts and hardware stay; product managers, technicians and general quality assurance are hidden
- [x] Title rules written, with tests from real titles
- [x] USA only: a job is hidden when every location is abroad
- [x] Log of hidden jobs: `jobs/hidden.csv`
- [x] Dry run on live data: list and counts reviewed (you)
- [x] Applied to new and already listed jobs: 7,855 -> 6,032 shown, audit 0 problems

## Step 3. New dedupe
- [x] New matching rules designed and approved (you): company job id first, company link preferred, one row per group of openings
- [x] Built with tests: reposts merge, different openings with the same title stay separate
- [x] Old matching code removed
- [x] Dry run: before and after counts reviewed (you)
- [x] Attempts to break it: 6 weaknesses found and fixed
- [x] Applied, audit 0 problems
- [x] Empty-source drill: stored jobs are not wiped
- [x] 3 day pages spot-checked (you)

## Step 4. Two repos
- [x] Website repo name (`job-tracker`) and statuses (Applied, Interviewing, Offer, Rejected) chosen (you)
- [x] Website repo created, GitHub Pages on
- [x] Statuses saved in the browser at once, with backup and restore. No sync until Firebase (step 8)
- [x] Status reading and saving kept in one file, so Firebase can replace it later
- [x] 4 applied marks moved
- [x] Website, Applied column, issue handling and `mark` removed from `job-radar`
- [x] `job-radar` run and audit still pass
- [x] Old website turned off: Settings > Pages > Unpublish site (you)

## Steps 5, 6 and 8. Website, browser tests, Firebase
In [job-tracker's checklist](https://github.com/Krishan101/job-tracker/blob/main/docs/CHECKLIST.md).

## Step 7. Review and docs
- [x] Links between all files and functions drawn (PLAN, "Who uses what")
- [x] Every file reviewed, unused settings, functions and scripts removed
- [x] All 8 sources checked with an independent reader: nothing missing
- [x] The boards' own pages on GitHub compared too: every open job is stored
- [x] That comparison runs every day after the audit, and a missing job sends an email
- [x] Hidden jobs reviewed: 67 tech jobs were hidden by mistake, now shown
- [x] Stored jobs, pages and website files compared: no differences
- [x] README, PLAN and TESTS rewritten for the final setup

## Step 9. Presentable repo
- [x] README: counts, graph of new jobs per day in light and dark, last 7 days, older days folded away

## Later
- [ ] Renew the `job-radar-timer` token before 2027-12-10 (you)

# Job Radar

New tech internships and new-grad jobs in the USA, collected every 15 minutes from 8 job boards on GitHub. Every job is listed once.

**Last 7 full days:** 1,408 new jobs, 739 internships and 669 full-time

**[Newest jobs](jobs/2027-01-02.md)** | **[Website and application tracker](https://krishan101.github.io/job-tracker/)** | [How it works](docs/PLAN.md)

## New jobs per day

<a href="https://krishan101.github.io/job-tracker/"><picture><source media="(prefers-color-scheme: dark)" srcset="jobs/chart-dark.svg"><img src="jobs/chart-light.svg" width="100%" alt="Line graph of new internships and full-time jobs per day, Dec 19 to Jan 1. The numbers are in the table."></picture></a>

| Date | New | Internships | Full-time |
|---|---|---|---|
| [Sat, Jan 2](jobs/2027-01-02.md) | 2 | 1 | 1 |
| [Fri, Jan 1](jobs/2027-01-01.md) | 117 | 40 | 77 |
| [Thu, Dec 31](jobs/2026-12-31.md) | 169 | 64 | 105 |
| [Wed, Dec 30](jobs/2026-12-30.md) | 186 | 87 | 99 |
| [Tue, Dec 29](jobs/2026-12-29.md) | 177 | 84 | 93 |
| [Mon, Dec 28](jobs/2026-12-28.md) | 249 | 126 | 123 |
| [Sun, Dec 27](jobs/2026-12-27.md) | 109 | 59 | 50 |

<details>
<summary>Older days</summary>

| Date | New | Internships | Full-time |
|---|---|---|---|
| [Sat, Dec 26, 2026](jobs/2026-12-26.md) | 401 | 279 | 122 |
| [Fri, Dec 25, 2026](jobs/2026-12-25.md) | 283 | 179 | 104 |
| [Thu, Dec 24, 2026](jobs/2026-12-24.md) | 162 | 84 | 78 |
| [Wed, Dec 23, 2026](jobs/2026-12-23.md) | 243 | 132 | 111 |
| [Tue, Dec 22, 2026](jobs/2026-12-22.md) | 193 | 102 | 91 |
| [Mon, Dec 21, 2026](jobs/2026-12-21.md) | 252 | 157 | 95 |
| [Sun, Dec 20, 2026](jobs/2026-12-20.md) | 73 | 46 | 27 |
| [Sat, Dec 19, 2026](jobs/2026-12-19.md) | 90 | 49 | 41 |
| [Fri, Dec 18, 2026](jobs/2026-12-18.md) | 282 | 172 | 110 |
| [Thu, Dec 17, 2026](jobs/2026-12-17.md) | 341 | 176 | 165 |
| [Wed, Dec 16, 2026](jobs/2026-12-16.md) | 342 | 178 | 164 |
| [Tue, Dec 15, 2026](jobs/2026-12-15.md) | 346 | 178 | 168 |
| [Mon, Dec 14, 2026](jobs/2026-12-14.md) | 296 | 181 | 115 |
| [Sun, Dec 13, 2026](jobs/2026-12-13.md) | 57 | 41 | 16 |
| [Sat, Dec 12, 2026](jobs/2026-12-12.md) | 119 | 69 | 50 |
| [Fri, Dec 11, 2026](jobs/2026-12-11.md) | 372 | 185 | 187 |
| [Thu, Dec 10, 2026](jobs/2026-12-10.md) | 381 | 235 | 146 |
| [Wed, Dec 9, 2026](jobs/2026-12-09.md) | 337 | 176 | 161 |
| [Tue, Dec 8, 2026](jobs/2026-12-08.md) | 273 | 139 | 134 |

</details>

11,719 listings from before the first day are stored, so they never show up as new, but not listed.

## Good to know

- Only tech roles in the USA are shown. Everything left out, with the reason, is in [jobs/hidden.csv](jobs/hidden.csv).
- The apply link goes to the company whenever one is known, otherwise to Jobright.
- Added is when Job Radar first saw the job. It shows `-` where the source gives only a date.
- [AUDIT.md](AUDIT.md) is the daily check that no listing was missed.

## Sources

| Board | Repos |
|---|---|
| SimplifyJobs | [Summer2027-Internships](https://github.com/SimplifyJobs/Summer2027-Internships), [New-Grad-Positions](https://github.com/SimplifyJobs/New-Grad-Positions) |
| vanshb03 | [Summer2027-Internships](https://github.com/vanshb03/Summer2027-Internships), [New-Grad-2027](https://github.com/vanshb03/New-Grad-2027) |
| speedyapply | [2027-SWE-College-Jobs](https://github.com/speedyapply/2027-SWE-College-Jobs), [2027-AI-College-Jobs](https://github.com/speedyapply/2027-AI-College-Jobs) |
| Jobright | [2026-Software-Engineer-Internship](https://github.com/jobright-ai/2026-Software-Engineer-Internship), [2026-Software-Engineer-New-Grad](https://github.com/jobright-ai/2026-Software-Engineer-New-Grad) |

## Folders

| Folder | What is in it |
|---|---|
| `jobs/` | A page per day, and the hidden jobs |
| `data/` | Every job ever seen. Everything else is made from it |
| `site-data/` | The same jobs for the website |
| `job_radar/` | The code |
| `tests/`, `scripts/`, `docs/` | Tests, the daily check of the sources, and the plan, checklist, log and test list |

_This page is written by the code (`job_radar/pages.py`). Changes made here by hand are overwritten._

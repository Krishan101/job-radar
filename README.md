# Job Radar

New tech internships and new-grad jobs in the USA, collected every 15 minutes from 8 community job boards on GitHub. Each job appears once, on the day it was first seen.

**[Newest jobs](jobs/2027-01-02.md)** | **[Website and application tracker](https://krishan101.github.io/job-tracker/)** | [How it works](docs/PLAN.md)

## Jobs per day

| Date | New | Internships | Full-time |
|---|---|---|---|
| [2027-01-02](jobs/2027-01-02.md) | 2 | 1 | 1 |
| [2027-01-01](jobs/2027-01-01.md) | 117 | 40 | 77 |
| [2026-12-31](jobs/2026-12-31.md) | 169 | 64 | 105 |
| [2026-12-30](jobs/2026-12-30.md) | 186 | 87 | 99 |
| [2026-12-29](jobs/2026-12-29.md) | 177 | 84 | 93 |
| [2026-12-28](jobs/2026-12-28.md) | 249 | 126 | 123 |
| [2026-12-27](jobs/2026-12-27.md) | 109 | 59 | 50 |
| [2026-12-26](jobs/2026-12-26.md) | 401 | 279 | 122 |
| [2026-12-25](jobs/2026-12-25.md) | 283 | 179 | 104 |
| [2026-12-24](jobs/2026-12-24.md) | 162 | 84 | 78 |
| [2026-12-23](jobs/2026-12-23.md) | 243 | 132 | 111 |
| [2026-12-22](jobs/2026-12-22.md) | 193 | 102 | 91 |
| [2026-12-21](jobs/2026-12-21.md) | 252 | 157 | 95 |
| [2026-12-20](jobs/2026-12-20.md) | 73 | 46 | 27 |
| [2026-12-19](jobs/2026-12-19.md) | 90 | 49 | 41 |
| [2026-12-18](jobs/2026-12-18.md) | 282 | 172 | 110 |
| [2026-12-17](jobs/2026-12-17.md) | 341 | 176 | 165 |
| [2026-12-16](jobs/2026-12-16.md) | 342 | 178 | 164 |
| [2026-12-15](jobs/2026-12-15.md) | 346 | 178 | 168 |
| [2026-12-14](jobs/2026-12-14.md) | 296 | 181 | 115 |
| [2026-12-13](jobs/2026-12-13.md) | 57 | 41 | 16 |
| [2026-12-12](jobs/2026-12-12.md) | 119 | 69 | 50 |
| [2026-12-11](jobs/2026-12-11.md) | 372 | 185 | 187 |
| [2026-12-10](jobs/2026-12-10.md) | 381 | 235 | 146 |
| [2026-12-09](jobs/2026-12-09.md) | 337 | 176 | 161 |
| [2026-12-08](jobs/2026-12-08.md) | 273 | 139 | 134 |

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

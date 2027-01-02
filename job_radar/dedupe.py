"""Dedupe: is an incoming listing a job we already have?

1. Same id in the source repo: same job.
2. Same company job id, read from the apply link. A link without an id may be a general careers page: link and title must match.
3. A listing without a company link (jobright, unresolved short link) has no company job id, so it is compared by
   company + title + season + city with jobs seen in the last WINDOW_DAYS. The company link always wins.
Two company links with different job ids are never the same job; pages show them as one row with several openings."""
import re
import urllib.parse as up
from datetime import date

from .normalize import canonical_url, norm_company, norm_title, same_place, same_term

WINDOW_DAYS = 30
SHORT_LINKS = {"go.vansh.nyc"}                    # lead to the company page
AGGREGATORS = {"jobright.ai", "simplify.jobs"}    # their own page, not the company's
ID_PARAMS = ("gh_jid", "jobid", "job_id", "jobreqid", "career_job_req_id", "reqid", "requisitionid", "opportunityid", "showjob", "job", "token")
# One host serves many companies and job numbers may repeat between them: trust the number only together with the company.
SHARED_HOSTS = ("adp.com", "dayforcehcm.com", "paycomonline.net", "saashr.com", "brassring.com", "successfactors.com", "successfactors.eu", "governmentjobs.com")
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
SEGMENT_ID = [re.compile(p) for p in (
    r"(\d+)",                                     # /jobs/182597
    r"(\d{5,})-.*",                               # /details/200698930-3956, /744000166006189-data-analyst
    r"([0-9a-f]{12})(?:-.*)?",                    # breezy.hr /p/dab2f4d1a81a-qa-engineer
    r"([0-9a-f]{32})",
    r"([0-9a-f]{10})",                            # workable /j/4b78b681e6
    r"([a-z]{1,5}[-_]?(?:\d{4}-)?\d{3,}[a-z]?)",  # /job/R117661, /job/P-100099, /job/TRCR_2026-26961
)]


def host(url):
    return up.urlsplit(url.strip()).netloc.lower().removeprefix("www.")


def link_rank(url):
    """0 company page, 1 short link to it, 2 aggregator. The lowest becomes the apply link."""
    h = host(url)
    return 2 if h in AGGREGATORS else 1 if h in SHORT_LINKS else 0


def has_company_link(urls):
    return any(link_rank(u) == 0 for u in urls)


def job_id(url):
    """The company's own job id in an apply link, or None."""
    s = up.urlsplit(url.strip())
    h, path = host(url), up.unquote(f"{s.path}/{s.fragment}").lower()   # careers.oracle.com keeps the job in the #part
    if h.endswith((".myworkdayjobs.com", ".myworkdaysite.com")):
        m = re.search(r"/job/.*_([a-z0-9-]*\d[a-z0-9-]*)(?:/|$)", path)
        if not m:
            return None
        base = re.sub(r"-\d{1,2}$", "", m.group(1))           # "-1" marks a repost
        return base if len(re.findall(r"\d", base)) >= 3 else m.group(1)
    query = {k.lower(): v.strip().lower() for k, v in up.parse_qsl(s.query)}
    for p in ID_PARAMS:
        if re.search(r"\d", query.get(p, "")):
            return query[p]
    uuids = UUID.findall(path)
    if uuids:
        return uuids[-1]
    parts = [p for p in path.split("/") if p]
    for host_end, before in (("applytojob.com", "apply"), ("jobvite.com", "job")):
        if h.endswith(host_end) and before in parts[:-1]:
            return parts[parts.index(before) + 1]
    for part in reversed(parts):
        for rule in SEGMENT_ID:
            m = rule.fullmatch(part)
            if m:
                return m.group(1)
    return query.get("id") or None          # a bare "id" is the weakest sign, so it comes last


def keys(url, company, title):
    """What identifies the job behind a link. Two listings sharing any key are the same job."""
    if link_rank(url):
        return {canonical_url(url)}
    jid, no_id = job_id(url), {f"{canonical_url(url)}#{norm_title(title)}"}
    if not jid:
        return no_id
    h = host(url)
    m = re.match(r"/(?:[a-z]{2}-[a-z]{2}/)?recruiting/([^/]+)/", up.urlsplit(url).path.lower())
    site = m.group(1) if h.endswith(".myworkdaysite.com") and m else h.split(".")[0] if h.endswith(".myworkdayjobs.com") else h
    found = set()
    if len(jid) >= 4:                             # same id on two of the company's sites
        found.add(f"{norm_company(company)}#{jid}")
    if not h.endswith(SHARED_HOSTS):
        found.add(f"{site}#{jid}")
    return found or no_id


def same_listing(state, title_key, title, locations, urls, today, listed_now):
    """Rule 3: the job an incoming listing repeats, or None.
    listed_now(job): the aggregator shows that job and this one side by side, so they are two openings, not a repost."""
    direct, found = has_company_link(urls), []
    for jid in state.by_title.get(title_key, []):
        job = state.jobs[jid]
        if direct and has_company_link(job["urls"]):
            continue                              # both have a company link with different ids
        if (date.fromisoformat(today) - date.fromisoformat(job["last_seen_day"])).days > WINDOW_DAYS:
            continue
        if locations and job["locations"] and not same_place(locations, job["locations"]):
            continue
        if not same_term(title, job["title"]):
            continue
        if not direct and not has_company_link(job["urls"]) and listed_now(job):
            continue
        found.append(job)
    return max(found, key=lambda j: (has_company_link(j["urls"]), j["first_seen"]), default=None)

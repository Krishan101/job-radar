"""Text cleaning, canonical URLs and dedupe keys."""
import re
import unicodedata
import urllib.parse as up

DROP_PARAMS = {"ref", "source", "src", "gh_src", "lever-source", "embed", "mobile", "needsredirect",
               "icims", "ats", "lang", "nl", "fr", "oga", "cid"}
AGGREGATOR_HOSTS = {"jobright.ai", "go.vansh.nyc"}
COMPANY_SUFFIXES = {"inc", "llc", "corp", "corporation", "incorporated", "ltd", "limited", "co", "plc", "gmbh"}
CITY_ALIASES = {"nyc": "new york", "new york city": "new york", "sf": "san francisco"}


def clean_text(s):
    """Display cleanup: NFKC, drop emoji/symbols/control chars, collapse whitespace."""
    s = unicodedata.normalize("NFKC", s or "")
    s = "".join(ch for ch in s if unicodedata.category(ch) not in ("So", "Cs", "Cc", "Cf"))
    return re.sub(r"\s+", " ", s).strip()


def clean_title(s):
    return re.sub(r"\s*Job Details\s*/\s*\S+\s*$", "", clean_text(s)).strip()


def _fold(s):
    s = clean_text(s).casefold().replace("&", " and ")
    return re.sub(r"[^\w\s]", " ", s)


def norm_company(s):
    words = _fold(s).split()
    while len(words) > 1 and words[-1] in COMPANY_SUFFIXES:
        words.pop()
    return " ".join(words)


def norm_title(s):
    s = _fold(clean_title(s))
    s = re.sub(r"\b(summer|fall|winter|spring|autumn)\s*'?(\d{2}|\d{4})\b", " ", s)
    s = re.sub(r"\b20\d\d\b", " ", s)
    s = re.sub(r"\binternship\b", "intern", s)
    return " ".join(s.split())


def fuzzy_key(company, title):
    return f"{norm_company(company)}|{norm_title(title)}"


def city(location):
    c = location.split(",")[0]
    c = re.sub(r"\s*\+\d+$", "", c).casefold().strip()
    if c.startswith("remote"):
        return "remote"
    return CITY_ALIASES.get(c, c)


def cities(locations):
    return {city(l) for l in locations if l.strip()}


def canonical_url(url):
    s = up.urlsplit(url.strip())
    host = s.netloc.lower().removeprefix("www.")
    query = [(k, v) for k, v in up.parse_qsl(s.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in DROP_PARAMS]
    q = up.urlencode(sorted(query))
    return host + s.path.rstrip("/") + (f"?{q}" if q else "")


def is_aggregator(url):
    return up.urlsplit(url).netloc.lower().removeprefix("www.") in AGGREGATOR_HOSTS


def excluded(title, keywords):
    t = clean_text(title).casefold()
    return any(re.search(rf"\b{re.escape(k.casefold())}\b", t) for k in keywords)


UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"


def ats_key(url, company):
    """Job-system key: the same posting behind differently formatted links (PLAN 7a). None if unknown."""
    s = up.urlsplit(url.strip())
    host = s.netloc.lower().removeprefix("www.")
    path = s.path.lower()
    q = {k.lower(): v for k, v in up.parse_qsl(s.query)}
    if host.endswith((".myworkdayjobs.com", ".myworkdaysite.com")):
        m = re.match(r"/(?:[a-z]{2}-[a-z]{2}/)?recruiting/([^/]+)/", path)
        tenant = m.group(1) if m else host.split(".")[0]
        m = re.search(r"/job/.*_([a-z0-9-]*\d[a-z0-9-]*)(?:/|$)", path)
        return f"workday:{tenant}:{re.sub(r'(?<=\d)-\d{1,2}$', '', m.group(1))}" if m else None
    if host.endswith((".icims.com", ".jibeapply.com")) or "icims" in q:
        m = re.match(r"/jobs/(\d+)(?:/|$)", path)
        return f"icims:{norm_company(company)}:{m.group(1)}" if m else None
    if q.get("gh_jid", "").isdigit():
        return f"greenhouse:{q['gh_jid']}"
    if host.endswith("greenhouse.io"):
        m = re.search(r"/jobs/(\d+)(?:/|$)", path)
        jid = m.group(1) if m else q.get("token", "")
        return f"greenhouse:{jid}" if jid.isdigit() else None
    for name, domain in (("lever", "lever.co"), ("ashbyhq", "ashbyhq.com")):
        if host.endswith(domain):
            m = re.match(rf"/[^/]+/({UUID})(?:/|$)", path)
            return f"{name}:{m.group(1)}" if m else None
    return None

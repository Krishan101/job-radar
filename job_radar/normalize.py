"""Text cleaning and canonical URLs."""
import re
import unicodedata
import urllib.parse as up

DROP_PARAMS = {"ref", "source", "src", "gh_src", "lever-source", "embed", "mobile", "needsredirect",
               "icims", "ats", "lang", "nl", "fr", "oga", "cid"}
COMPANY_SUFFIXES = {"inc", "llc", "corp", "corporation", "incorporated", "ltd", "limited", "co", "plc", "gmbh"}
CITY_ALIASES = {"nyc": "new york", "new york city": "new york", "sf": "san francisco"}
STATES = {"alabama": "al", "alaska": "ak", "arizona": "az", "arkansas": "ar", "california": "ca", "colorado": "co", "connecticut": "ct",
          "delaware": "de", "florida": "fl", "georgia": "ga", "hawaii": "hi", "idaho": "id", "illinois": "il", "indiana": "in", "iowa": "ia",
          "kansas": "ks", "kentucky": "ky", "louisiana": "la", "maine": "me", "maryland": "md", "massachusetts": "ma", "michigan": "mi",
          "minnesota": "mn", "mississippi": "ms", "missouri": "mo", "montana": "mt", "nebraska": "ne", "nevada": "nv", "new hampshire": "nh",
          "new jersey": "nj", "new mexico": "nm", "new york": "ny", "north carolina": "nc", "north dakota": "nd", "ohio": "oh", "oklahoma": "ok",
          "oregon": "or", "pennsylvania": "pa", "rhode island": "ri", "south carolina": "sc", "south dakota": "sd", "tennessee": "tn", "texas": "tx",
          "utah": "ut", "vermont": "vt", "virginia": "va", "washington": "wa", "west virginia": "wv", "wisconsin": "wi", "wyoming": "wy",
          "district of columbia": "dc", "puerto rico": "pr"}


def clean_text(s):
    """Display cleanup: NFKC, drop emoji/symbols/control chars, collapse whitespace."""
    s = unicodedata.normalize("NFKC", s or "")
    s = "".join(ch for ch in s if unicodedata.category(ch) not in ("So", "Cs", "Cc", "Cf"))
    return re.sub(r"\s+", " ", s).strip()


def clean_title(s):
    return re.sub(r"\s*Job Details\s*/\s*\S+\s*$", "", clean_text(s)).strip()


def _fold(s):
    s = clean_text(s).casefold().replace("&", " and ").replace("c++", "cplusplus").replace("c#", "csharp")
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


def same_term(a, b):
    """False when two titles name different seasons or years ("Summer 2027" / "Fall 2027"). One without any fits both."""
    for rule in (r"\b(spring|summer|fall|autumn|winter)\b", r"\b(20\d\d)\b"):
        x, y = set(re.findall(rule, a.casefold())), set(re.findall(rule, b.casefold()))
        if x and y and not x & y:
            return False
    return True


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


def same_place(a, b):
    """Two location lists share a city. The same city name in two states ("Columbus, OH" / "Columbus, GA") does not count."""
    for x in a:
        for y in b:
            if city(x) == city(y):
                rx, ry = region(x), region(y)
                if not rx or not ry or rx == ry:
                    return True
    return False


def region(location):
    """State code, or the last part for other countries; "" when it is not given."""
    parts = [p.strip() for p in re.sub(r"\s*\+\d+$", "", location).split(",")[1:]]
    parts = [p for p in parts if p.casefold() not in ("united states", "usa", "us")]
    return STATES.get(parts[0].casefold(), parts[0].casefold()) if parts else ""


def canonical_url(url):
    s = up.urlsplit(url.strip())
    host = s.netloc.lower().removeprefix("www.")
    query = [(k, v) for k, v in up.parse_qsl(s.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in DROP_PARAMS]
    q = up.urlencode(sorted(query))
    return host + s.path.rstrip("/") + (f"?{q}" if q else "")


def excluded(title, keywords):
    t = clean_text(title).casefold()
    return any(re.search(rf"\b{re.escape(k.casefold())}\b", t) for k in keywords)

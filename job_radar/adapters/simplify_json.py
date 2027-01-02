"""Simplify-schema listings.json (SimplifyJobs, vanshb03)."""
import json
import re

from . import FormatError, Row, is_http

SHORT_LINK = re.compile(r"^https://go\.vansh\.nyc/[0-9A-Za-z]+$")


def seasons(x):
    """SimplifyJobs: terms ["Summer 2027"]. vanshb03: season "Summer". "N/A" and other values are dropped."""
    terms = x.get("terms")
    if not isinstance(terms, list):
        terms = [x.get("season")]
    return [t.strip() for t in terms if isinstance(t, str) and re.match(r"\s*(winter|spring|summer|fall|autumn)\b", t, re.I)]


def parse(source, path, type_, body, warnings):
    try:
        data = json.loads(body)
    except (ValueError, UnicodeDecodeError) as e:
        raise FormatError(f"{path}: invalid JSON ({e})")
    if not isinstance(data, list):
        raise FormatError(f"{path}: expected a JSON list")

    prefix = source["repo"].split("/")[0].lower()
    rows = []
    for i, x in enumerate(data):
        try:
            if not (x.get("active") and x.get("is_visible", True)):
                continue
            url = (x.get("url") or "").strip()
            if not is_http(url):
                warnings.append(f"{path}[{i}]: bad url {url!r}, skipped")
                continue
            rows.append(Row(
                source=source["id"], type=type_,
                company=x["company_name"].strip(), title=x["title"].strip(),
                locations=[l.strip() for l in x.get("locations") or [] if l.strip()],
                url=url, native_key=f"{prefix}:{x['id']}",
                short_link=bool(SHORT_LINK.match(url)),
                extra={"sponsorship": x.get("sponsorship"), "posted_epoch": x.get("date_posted"),
                       **({"terms": seasons(x)} if seasons(x) else {})},
            ))
        except (KeyError, AttributeError, TypeError) as e:
            warnings.append(f"{path}[{i}]: malformed entry ({e}), skipped")
    return rows

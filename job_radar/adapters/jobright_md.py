"""jobright README.md: one markdown table, '↳' rows reuse the previous company."""
import re

from . import FormatError, Row, header_index, is_http, split_md_row, strip_tags

LINK = re.compile(r"^\*\*\[(.*)\]\((\S+?)\)\*\*$")   # greedy title: titles may contain brackets
JOB_ID = re.compile(r"jobright\.ai/jobs/info/([0-9a-f]{24})")
COLUMNS = {"company": ["company"], "title": ["job title", "position", "role"], "location": ["location"],
           "work_model": ["work model"], "posted": ["date posted"]}


def link_text(cell):
    m = LINK.match(cell)
    return (m.group(1).strip(), m.group(2)) if m else (strip_tags(cell.strip("* ")), "")


def parse(source, path, type_, body, warnings):
    text = body.decode("utf-8") if isinstance(body, bytes) else body
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if l.startswith("|") and "job title" in l.lower()), None)
    if start is None:
        raise FormatError(f"{path}: job table header not found")
    idx = header_index(split_md_row(lines[start]), COLUMNS)
    missing = {"company", "title"} - idx.keys()
    if missing:
        raise FormatError(f"{path}: missing columns {sorted(missing)}")

    rows, company = [], None
    for n, line in enumerate(lines[start + 1:], start + 2):
        if not line.startswith("|"):
            break
        if re.match(r"^\|\s*:?-{3,}", line):
            continue
        cells = split_md_row(line)
        if len(cells) <= max(idx.values()):
            warnings.append(f"{path}:{n}: short row, skipped")
            continue
        c = cells[idx["company"]]
        if c == "↳":
            if company is None:
                warnings.append(f"{path}:{n}: '↳' with no company above, skipped")
                continue
        else:
            company = link_text(c)[0]
        title, url = link_text(cells[idx["title"]])
        if not is_http(url):
            warnings.append(f"{path}:{n}: bad link {url!r}, skipped")
            continue
        m = JOB_ID.search(url)
        loc = cells[idx["location"]] if "location" in idx else ""
        rows.append(Row(
            source=source["id"], type=type_, company=company, title=title,
            locations=[loc] if loc else [], url=url,
            native_key=f"jobright:{m.group(1)}" if m else None,
            extra={"work_model": cells[idx["work_model"]] if "work_model" in idx else None,
                   "posted_raw": cells[idx["posted"]] if "posted" in idx else None},
        ))
    return rows

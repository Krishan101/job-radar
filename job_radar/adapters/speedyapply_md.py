"""speedyapply README.md / NEW_GRAD_USA.md: HTML-in-markdown tables between TABLE_*_START/END markers."""
import re

from . import FormatError, Row, header_index, is_http, split_md_row, strip_tags

BLOCK = re.compile(r"<!-- (TABLE_(?:\w+_)?)START -->(.*?)<!-- \1END -->", re.S)
HREF = re.compile(r'href="([^"]+)"')
COLUMNS = {"company": ["company"], "title": ["position", "role"], "location": ["location"],
           "salary": ["salary"], "apply": ["posting", "apply"], "age": ["age"]}


def parse(source, path, type_, body, warnings):
    text = body.decode("utf-8") if isinstance(body, bytes) else body
    blocks = BLOCK.findall(text)
    if not blocks:
        raise FormatError(f"{path}: no TABLE_*_START/END markers found")

    rows = []
    for marker, block in blocks:
        lines = [l for l in block.splitlines() if l.strip().startswith("|")]
        if not lines:
            raise FormatError(f"{path} {marker}: table has no header")
        idx = header_index(split_md_row(lines[0]), COLUMNS)
        missing = {"company", "title", "apply"} - idx.keys()
        if missing:
            raise FormatError(f"{path} {marker}: missing columns {sorted(missing)}")
        for line in lines[1:]:
            if re.match(r"^\|\s*:?-{3,}", line):
                continue
            cells = split_md_row(line)
            if len(cells) <= max(idx.values()):
                warnings.append(f"{path} {marker}: short row, skipped: {line[:80]}")
                continue
            href = HREF.search(cells[idx["apply"]])
            url = href.group(1) if href else ""
            if not is_http(url):
                warnings.append(f"{path} {marker}: bad apply link {url!r}, skipped")
                continue
            loc = strip_tags(cells[idx["location"]]) if "location" in idx else ""
            rows.append(Row(
                source=source["id"], type=type_,
                company=strip_tags(cells[idx["company"]]), title=strip_tags(cells[idx["title"]]),
                locations=[loc] if loc else [], url=url,
                extra={"salary": strip_tags(cells[idx["salary"]]) or None if "salary" in idx else None,
                       "age": strip_tags(cells[idx["age"]]) if "age" in idx else None},
            ))
    return rows

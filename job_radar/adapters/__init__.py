"""Source adapters: turn a fetched file into Rows."""
import html
import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit


class FormatError(Exception):
    """The file is not in the layout this adapter expects. Fails the whole source."""


@dataclass
class Row:
    source: str
    type: str
    company: str
    title: str
    locations: list
    url: str
    native_key: str = None
    short_link: bool = False
    extra: dict = field(default_factory=dict)


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def is_http(url):
    try:
        urlsplit(url or "")          # "http://[abc" raises: skip that row, never crash the run
    except ValueError:
        return False
    return bool(re.match(r"^https?://[^\s/]+", url or ""))


def split_md_row(line):
    """Split a markdown table row on unescaped pipes, unescape \\| in cells."""
    cells = re.split(r"(?<!\\)\|", line.strip())
    if cells and cells[0] == "":
        cells = cells[1:]
    if cells and cells[-1] == "":
        cells = cells[:-1]
    return [c.strip().replace("\\|", "|") for c in cells]


def header_index(cells, wanted):
    """Map logical names to column indexes by header text. wanted: {name: [header aliases]}."""
    lower = [c.lower() for c in cells]
    idx = {}
    for name, aliases in wanted.items():
        for a in aliases:
            if a in lower:
                idx[name] = lower.index(a)
                break
    return idx


def get_adapter(name):
    from . import jobright_md, simplify_json, speedyapply_md
    return {"simplify_json": simplify_json, "speedyapply_md": speedyapply_md,
            "jobright_md": jobright_md}[name]

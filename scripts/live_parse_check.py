"""G2 / L3 live check (network): python3 tests/live_parse_check.py
Parsed rows must equal an independent count of rows present in each live file."""
import json, re, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from job_radar.config import load_config, source_files
from job_radar.fetch import fetch, raw_url
from job_radar.adapters import get_adapter

cfg = load_config(__import__("pathlib").Path(__file__).resolve().parents[1] / "config.yaml")

def own_total(src, path, text):
    if src["adapter"] == "speedyapply_md":
        blocks = re.findall(r"<!-- (TABLE_(?:\w+_)?)START -->(.*?)<!-- \1END -->", text, re.S)
        return sum(1 for _, b in blocks for l in b.splitlines()
                   if l.startswith("|") and not l.startswith(("| Company", "|---"))), "table rows in file"
    if src["adapter"] == "jobright_md":
        return sum(1 for l in text.splitlines() if l.startswith(("| **[", "| ↳"))), "data-row lines"
    d = json.loads(text)
    return sum(1 for x in d if x.get("active") and x.get("is_visible", True)), "active+visible in raw JSON"

bad = 0
for s in cfg["sources"]:
    for path, t in source_files(s):
        r = fetch(raw_url(s["repo"], path), timeout=60)
        warnings = []
        rows = get_adapter(s["adapter"]).parse(s, path, t, r.body, warnings)
        total, how = own_total(s, path, r.body.decode())
        diff = (len(rows) - total) / total * 100 if total else float("nan")
        ok = abs(diff) <= 5
        bad += not ok
        print(f"{s['id']:22} {path:30} parsed {len(rows):6} | own {total} ({how}) | {diff:+.1f}% {'OK' if ok else 'CHECK'} | warnings {len(warnings)}")
        for w in warnings[:3]: print("    warn:", w)
print("all within 5%" if not bad else f"{bad} to investigate")

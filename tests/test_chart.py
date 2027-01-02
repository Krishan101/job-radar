"""The graph in the README, and the counts above it."""
import random
import re
import xml.etree.ElementTree as ET
from datetime import date, timedelta

from job_radar.chart import BOTTOM, DAYS, H, THEMES, W, per_day, svg
from job_radar.pages import readme


def days(numbers, start=date(2026, 12, 20)):
    """{day: jobs} from [(internships, full-time)]"""
    return {(start + timedelta(days=i)).isoformat(): [{"type": "internship"}] * a + [{"type": "full_time"}] * b for i, (a, b) in enumerate(numbers)}


def test_days_without_jobs_are_not_skipped():
    by_day = days([(3, 1), (2, 2), (5, 0)])
    del by_day["2026-12-21"]
    assert [(d.isoformat(), len(jobs)) for d, jobs in per_day(by_day, 30)] == [("2026-12-20", 4), ("2026-12-21", 0), ("2026-12-22", 5)]
    assert len(per_day(days([(1, 1)] * 50), 30)) == 30 and per_day({}, 30) == []


def test_bars_have_the_right_height_number_and_date():
    root = ET.fromstring(svg(days([(50, 50), (0, 0), (100, 100), (1, 0)], date(2026, 12, 30)), "light"))
    bars = [e for e in root.iter() if e.get("class") == "bar"]
    height = [-float(re.search(r"v(-[\d.]+)", b.get("d"))[1]) + 5 for b in bars[:2]]
    assert height[1] == 2 * height[0] and [b.get("fill") for b in bars] == [THEMES["light"][k] for k in ("bar", "bar", "newest")]
    words = ["".join(e.itertext()) for e in root.iter() if e.tag.endswith("text")]
    assert words == ["100", "Wed", "Dec 30", "0", "Thu", "31", "200", "Fri", "Jan 1", "1", "Sat", "2"]


def test_odd_numbers_stay_readable():
    random.seed(1)
    cases = [[], [(0, 0)], [(0, 0)] * 5, [(1, 0)], [(1999, 1), (1, 0), (0, 0)]]
    cases += [[(random.choice((0, 1, random.randrange(400))), random.choice((0, 2, random.randrange(1600)))) for _ in range(random.randrange(1, 40))] for _ in range(300)]
    for numbers in cases:
        for theme in THEMES:
            root = ET.fromstring(svg(days(numbers), theme))
            texts = [(float(e.get("x")), float(e.get("y")), "".join(e.itertext())) for e in root.iter() if e.tag.endswith("text")]
            assert all(20 <= x <= W - 20 and 12 <= y <= H for x, y, _ in texts), numbers
            assert [t for _, y, t in texts if y < H - BOTTOM] == [f"{a + b:,}" for a, b in numbers[-DAYS:]]


def test_readme_counts_and_folded_days():
    text = readme(days([(1, 1)] * 2 + [(3, 2)] * 7 + [(50, 50)]), 0)
    assert "**Last 7 full days:** 35 new jobs, 21 internships and 14 full-time" in text
    shown, folded = text.split("<summary>Older days</summary>")
    assert shown.count("](jobs/2026-12-") == 7 + 1 and folded.count("](jobs/2026-12-") == 3      # 7 days and the link to the newest
    assert "full days" not in readme(days([(1, 1)]), 0)

"""The graph in the README."""
import random
import re
import xml.etree.ElementTree as ET
from datetime import date, timedelta

import pytest

from job_radar.chart import DAYS, H, THEMES, W, full_days, scale, svg
from job_radar.pages import readme


def days(numbers, start=date(2026, 12, 20)):
    """{day: jobs} from [(internships, full-time)]"""
    return {(start + timedelta(days=i)).isoformat(): [{"type": "internship"}] * a + [{"type": "full_time"}] * b for i, (a, b) in enumerate(numbers)}


def test_newest_day_is_left_out_and_empty_days_count_as_zero():
    by_day = days([(3, 1), (2, 2), (5, 0), (9, 9)])
    del by_day["2026-12-21"]
    got = full_days(by_day, 30)
    assert [(d.isoformat(), n["internship"], n["full_time"]) for d, n in got] == [("2026-12-20", 3, 1), ("2026-12-21", 0, 0), ("2026-12-22", 5, 0)]
    assert len(full_days(days([(1, 1)] * 50), 30)) == 30


@pytest.mark.parametrize("top,want", [(0, (1, 2)), (1, (1, 2)), (9, (2, 10)), (279, (100, 300)), (300, (100, 300)), (501, (200, 600)), (12000, (5000, 15000))])
def test_scale(top, want):
    assert scale(top) == want


def test_points_stand_at_the_right_height():
    root = ET.fromstring(svg(full_days(days([(0, 100), (50, 100), (100, 0), (1, 1)]), 30), "light"))
    lines = [[float(p.split(",")[1]) for p in e.get("points").split()] for e in root.iter() if e.tag.endswith("polyline")]
    full_time, internships = lines
    assert internships[0] == full_time[2] and internships[2] == full_time[0] and internships[1] == (internships[0] + internships[2]) / 2


def test_odd_numbers_stay_readable():
    random.seed(1)
    cases = [[(0, 0)] * 5, [(0, 0), (1, 0), (0, 0)], [(5, 5)] * 9, [(99999, 1), (1, 1), (0, 0)], [(1, 1), (2, 2)] + [(300, 300)] * 2]
    cases += [[(random.choice((0, 1, random.randrange(400))), random.choice((0, 2, random.randrange(4000)))) for _ in range(random.randrange(3, 60))] for _ in range(300)]
    for numbers in cases:
        for theme in THEMES:
            root = ET.fromstring(svg(full_days(days(numbers), DAYS), theme))
            texts = [(float(e.get("x")), float(e.get("y")), "".join(e.itertext())) for e in root.iter() if e.tag.endswith("text")]
            assert all(0 <= x <= W and 8 <= y <= H for x, y, _ in texts), numbers
            a, b = sorted(y for _, y, t in texts if re.search("Internships|Full-time", t))
            assert b - a >= 16.9 and b <= H - 42, numbers
            assert [t for _, y, t in texts if y == H - 8] == [f"{a + b:,}" for a, b in numbers[:-1][-DAYS:]] + ["Total"]


def test_no_graph_before_there_are_two_full_days():
    for n in (0, 1, 2):
        by_day = days([(1, 2)] * n)
        assert svg(full_days(by_day, 30), "light") == "" and "<picture>" not in readme(by_day, 0)
    assert "<picture>" in readme(days([(1, 2)] * 3), 0)


def test_readme_counts_and_folded_days():
    text = readme(days([(1, 1)] * 2 + [(3, 2)] * 7 + [(50, 50)]), 0)
    assert "**Last 7 full days:** 35 new jobs, 21 internships and 14 full-time" in text
    shown, folded = text.split("<summary>Older days</summary>")
    assert shown.count("](jobs/2026-12-") == 7 + 1 and folded.count("](jobs/2026-12-") == 3      # 7 days and the link to the newest

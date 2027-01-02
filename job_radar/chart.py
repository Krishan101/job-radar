"""The graph in the README: new internships and full-time jobs per day with the daily total, as SVG, one file for light and one for dark mode."""
from datetime import date, timedelta

DAYS = 14                # with more days the totals would not fit
W, H, LEFT, RIGHT, TOP, BOTTOM = 680, 272, 40, 118, 18, 52
# Blue and green checked for colour blindness and contrast on GitHub's two backgrounds
THEMES = {
    "light": {"ink": "#1f2328", "muted": "#59636e", "grid": "#e4e8ed", "internship": "#3f78c2", "full_time": "#1f9a7d", "ground": "#ffffff"},
    "dark": {"ink": "#e6edf3", "muted": "#9198a1", "grid": "#252c35", "internship": "#5b93d9", "full_time": "#35a88c", "ground": "#0d1117"},
}
NAMES = {"internship": "Internships", "full_time": "Full-time"}
STYLE = ("<style>.line{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round;stroke-dasharray:1;animation:draw 1.4s ease-out}"
         "@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}@media(prefers-reduced-motion:reduce){.line{animation:none}}</style>")


def full_days(by_day, limit):
    """[(date, {type: number})], oldest first, for the last finished days. The newest day is left out: it is still filling up."""
    if len(by_day) < 2:
        return []
    days = [date.fromisoformat(d) for d in by_day]
    last = max(days) - timedelta(days=1)
    first = max(min(days), last - timedelta(days=limit - 1))
    out = []
    for i in range((last - first).days + 1):          # a day without jobs counts as 0
        day = first + timedelta(days=i)
        jobs = by_day.get(day.isoformat(), [])
        out.append((day, {t: sum(j["type"] == t for j in jobs) for t in NAMES}))
    return out


def scale(top):
    """(distance between grid lines, highest line) with 2 to 5 lines above 0."""
    step = next(s * 10 ** e for e in range(9) for s in (1, 2, 5) if s * 10 ** e * 5 >= top)
    return step, max(2, -(-top // step)) * step


def svg(days, theme):
    """The graph, or "" when there are not yet two full days to connect."""
    if len(days) < 2:
        return ""
    c, last = THEMES[theme], len(days) - 1
    step, high = scale(max(n for _, counts in days for n in counts.values()))

    def x(i):
        return round(LEFT + (W - LEFT - RIGHT) * i / last, 1)

    def y(n):
        return round(TOP + (H - TOP - BOTTOM) * (1 - n / high), 1)

    def text(px, py, words, color="muted", more=""):
        return f'<text x="{px}" y="{py}" fill="{c[color]}"{more}>{words}</text>'

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-size="13" '
           'font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">', STYLE]
    for n in range(0, high + 1, step):
        out += [f'<path d="M{LEFT} {y(n)}H{W - RIGHT}" stroke="{c["grid"]}"/>', text(LEFT - 8, y(n) + 4, f"{n:,}", more=' text-anchor="end"')]
    for i, (day, counts) in enumerate(days):
        month = f"{day:%b} " if i == 0 or day.day == 1 else ""
        out += [text(x(i), H - 30, f"{month}{day.day}", more=' text-anchor="middle"'),
                text(x(i), H - 8, f"{sum(counts.values()):,}", "ink", ' text-anchor="middle" font-weight="600"')]
    out.append(text(W - RIGHT + 24, H - 8, "Total"))
    for kind in ("full_time", "internship"):
        points = " ".join(f"{x(i)},{y(counts[kind])}" for i, (_, counts) in enumerate(days))
        out += [f'<polyline class="line" pathLength="1" points="{points}" stroke="{c[kind]}"/>',
                f'<circle cx="{x(last)}" cy="{y(days[last][1][kind])}" r="4" fill="{c[kind]}" stroke="{c["ground"]}" stroke-width="2"/>']
    # Names next to the ends of the lines, kept apart when the lines end close together
    upper, lower = sorted(NAMES, key=lambda kind: -days[last][1][kind])
    a, b = y(days[last][1][upper]) + 4, y(days[last][1][lower]) + 4
    if b - a < 17:
        a, b = (a + b) / 2 - 8.5, (a + b) / 2 + 8.5
        up = max(0, b - y(0) - 4)                     # not into the dates
        a, b = a - up, b - up
    for kind, py in ((upper, a), (lower, b)):
        out.append(text(W - RIGHT + 12, round(py, 1), f'<tspan font-weight="600">{days[last][1][kind]:,}</tspan> {NAMES[kind]}', "ink"))
    best, i, kind = max((counts[k], i, k) for i, (_, counts) in enumerate(days) for k in counts)
    if i != last:                                     # the highest point; the last one already has its number
        out.append(text(max(x(i), LEFT + 14), y(best) - 8, f"{best:,}", "ink", f' text-anchor="middle" font-weight="600" stroke="{c["ground"]}" stroke-width="5" paint-order="stroke"'))
    return "".join(out) + "</svg>\n"

"""The graph in the README: one bar per day with its number of new jobs, as SVG, one file for light and one for dark mode."""
from datetime import date, timedelta

DAYS = 14
W, H, TOP, BOTTOM, BAR = 680, 250, 26, 44, 34          # BAR: width of a bar
THEMES = {          # newest: lighter, because that day is still filling up
    "light": {"ink": "#1f2328", "muted": "#59636e", "line": "#d1d9e0", "bar": "#5b93d9", "newest": "#c8daf1"},
    "dark": {"ink": "#e6edf3", "muted": "#9198a1", "line": "#3d444d", "bar": "#5b93d9", "newest": "#2f4a6b"},
}
STYLE = ("<style>.bar{transform-box:fill-box;transform-origin:bottom;animation:grow .7s ease-out}@keyframes grow{from{transform:scaleY(0)}}"
         "@media(prefers-reduced-motion:reduce){.bar{animation:none}}</style>")


def per_day(by_day, limit):
    """[(date, jobs)] of the newest days, oldest first. A day without any job is included, with an empty list."""
    days = [date.fromisoformat(d) for d in by_day]
    if not days:
        return []
    first = max(min(days), max(days) - timedelta(days=limit - 1))
    return [(d, by_day.get(d.isoformat(), [])) for d in (first + timedelta(days=i) for i in range((max(days) - first).days + 1))]


def svg(by_day, theme):
    c, days = THEMES[theme], per_day(by_day, DAYS)
    base, step = H - BOTTOM, W / DAYS
    top = max((len(jobs) for _, jobs in days), default=0) or 1

    def text(x, y, words, color, more=""):
        return f'<text x="{x:.1f}" y="{y:.1f}" fill="{c[color]}" text-anchor="middle"{more}>{words}</text>'

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-size="13" '
           'font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif">', STYLE]
    for i, (day, jobs) in enumerate(days):
        middle = step * (i + .5)
        tall = (base - TOP) * len(jobs) / top
        if jobs:
            tall = max(tall, 3)
            r = min(5, tall)                          # round corners at the top only
            out.append(f'<path class="bar" d="M{middle - BAR / 2:.1f} {base}v{r - tall:.1f}q0 {-r:.1f} {r:.1f} {-r:.1f}h{BAR - 2 * r:.1f}q{r:.1f} 0 {r:.1f} {r:.1f}v{tall - r:.1f}z" '
                       f'fill="{c["newest" if i == len(days) - 1 else "bar"]}"/>')
        out += [text(middle, base - tall - 7, f"{len(jobs):,}", "ink", ' font-weight="600"'),
                text(middle, base + 18, f"{day:%a}", "muted"),
                text(middle, base + 35, f"{day:%b} {day.day}" if i == 0 or day.day == 1 else day.day, "muted", ' font-size="12"')]
    out.append(f'<path d="M0 {base + .5}H{W}" stroke="{c["line"]}"/>')
    return "".join(out) + "</svg>\n"

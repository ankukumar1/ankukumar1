"""Draw assets/contributions.svg from the public GitHub contribution calendar.

Standard library only, no token needed. Usage: python3 scripts/contributions.py
"""
import re
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path

USER = "ankukumar1"
OUT = Path(__file__).resolve().parent.parent / "assets" / "contributions.svg"
PANEL, CREAM, YELLOW = "#2a2359", "#fff4e0", "#ffc93c"
LEVELS = ["#3d3573", "#24705d", "#2fa37d", "#46d9a0", "#c4ffe2"]
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
X0, Y0, STEP, CELL = 68, 92, 14, 11

request = urllib.request.Request(
    f"https://github.com/users/{USER}/contributions",
    headers={"User-Agent": "Mozilla/5.0 (contribution calendar)"},
)
page = urllib.request.urlopen(request, timeout=30).read().decode()

levels = {}
for tag in re.findall(r"<td[^>]*data-date=[^>]*>", page):
    day = re.search(r'data-date="(\d{4}-\d\d-\d\d)"', tag)
    level = re.search(r'data-level="([0-4])"', tag)
    if day and level:
        levels[date.fromisoformat(day[1])] = int(level[1])
total = re.search(r"([\d,]+)\s+contributions?\s+in the last year", page)
if len(levels) < 300 or not total:
    sys.exit("GitHub's calendar page could not be read; keeping the old image.")

first = min(levels)
start = first - timedelta(days=(first.weekday() + 1) % 7)  # weeks start on Sunday
weeks = {}
for day, level in sorted(levels.items()):
    weeks.setdefault((day - start).days // 7, []).append((day, level))


def text(x, y, size, value, fill=CREAM, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{value}</text>'


body, last_label = [], -9
for week, days in weeks.items():
    x = X0 + week * STEP
    month_start = next((d for d, _ in days if d.day <= 7), None)
    new_month = month_start and (week == 0 or month_start.month != weeks[week - 1][0][0].month)
    if new_month and week - last_label > 2 and week < max(weeks) - 1:
        body.append(text(x, Y0 - 10, 13, month_start.strftime("%b")))
        last_label = week
    cells = "".join(
        f'<rect class="{"s" if level == 4 else "c"}" x="{x}" y="{Y0 + (day - start).days % 7 * STEP}" '
        f'width="{CELL}" height="{CELL}" rx="3" fill="{LEVELS[level]}"/>'
        for day, level in days
    )
    body.append(f'<g class="w" style="animation-delay:{week * 0.06:.2f}s">{cells}</g>')
for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
    body.append(text(30, Y0 + row * STEP + 10, 13, name))
legend = "".join(
    f'<rect x="{706 + i * 15}" y="209" width="{CELL}" height="{CELL}" rx="3" fill="{c}"/>'
    for i, c in enumerate(LEVELS)
)
title = f"{total[1]} contributions in the last year"
OUT.write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="850" height="240" viewBox="0 0 850 240" role="img" aria-labelledby="t" font-family="{FONT}"><title id="t">{title}</title>
<style>.w{{animation:w 7s ease-in-out infinite}}.s{{animation:s 2.4s ease-in-out infinite}}@keyframes w{{0%,14%,100%{{transform:translateY(0)}}7%{{transform:translateY(-6px)}}}}@keyframes s{{50%{{fill:{YELLOW}}}}}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<rect width="850" height="240" rx="24" fill="{PANEL}"/>
{text(30, 46, 22, title, YELLOW, 'font-weight="700"')}
{"".join(body)}
{text(700, 219, 13, "Less", extra='text-anchor="end"')}{legend}{text(786, 219, 13, "More")}
</svg>
''')
print(title, "|", len(levels), "days |", len(weeks), "weeks")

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
CARD, BORDER, INK, MUTED = "#ffffff", "#d1d9e0", "#1f2328", "#59636e"
LEVELS = ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"]
TIP_SECONDS = 3  # how long each automatic tooltip stays up
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
X0, Y0, STEP, CELL = 68, 92, 14, 11

request = urllib.request.Request(
    f"https://github.com/users/{USER}/contributions",
    headers={"User-Agent": "Mozilla/5.0 (contribution calendar)"},
)
page = urllib.request.urlopen(request, timeout=30).read().decode()

tips = dict(re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', page))
levels, labels = {}, {}
for tag in re.findall(r"<td[^>]*data-date=[^>]*>", page):
    day = re.search(r'data-date="(\d{4}-\d\d-\d\d)"', tag)
    level = re.search(r'data-level="([0-4])"', tag)
    cell_id = re.search(r'id="([^"]+)"', tag)
    if day and level and cell_id:
        when = date.fromisoformat(day[1])
        levels[when] = int(level[1])
        count = re.match(r"[\d,]+|No", tips.get(cell_id[1], ""))
        if count:
            noun = "contribution" if count[0] == "1" else "contributions"
            labels[when] = f"{count[0]} {noun} on {when:%b} {when.day}"
total = re.search(r"([\d,]+)\s+contributions?\s+in the last year", page)
if len(levels) < 300 or len(labels) < 300 or not total:
    sys.exit("GitHub's calendar page could not be read; keeping the old image.")

first = min(levels)
start = first - timedelta(days=(first.weekday() + 1) % 7)  # weeks start on Sunday
weeks = {}
for day, level in sorted(levels.items()):
    weeks.setdefault((day - start).days // 7, []).append((day, level))


def text(x, y, size, value, fill=INK, extra=""):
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
        f'<rect x="{x}" y="{Y0 + (day - start).days % 7 * STEP}" width="{CELL}" height="{CELL}" '
        f'rx="2.5" fill="{LEVELS[level]}"><title>{labels.get(day, "")}</title></rect>'
        for day, level in days
    )
    body.append(f'<g class="w" style="animation-delay:{week * 0.06:.2f}s">{cells}</g>')
for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
    body.append(text(30, Y0 + row * STEP + 10, 13, name, MUTED))

# Tooltips that take turns on the five busiest days, in date order
def count_of(day):
    number = labels[day].split()[0].replace(",", "")
    return int(number) if number.isdigit() else 0


busiest = sorted(sorted(labels, key=count_of)[-5:])
callouts = ""
for i, day in enumerate(busiest):
    x = X0 + (day - start).days // 7 * STEP
    y = Y0 + (day - start).days % 7 * STEP
    width = len(labels[day]) * 7 + 20
    left = min(max(x + CELL / 2 - width / 2, 12), 838 - width)
    callouts += (
        f'<g class="t" style="animation-delay:{i * TIP_SECONDS}s">'
        f'<rect x="{x - 2}" y="{y - 2}" width="{CELL + 4}" height="{CELL + 4}" rx="4" fill="none" stroke="{INK}" stroke-width="2"/>'
        f'<rect x="{left}" y="{y - 38}" width="{width}" height="28" rx="6" fill="{INK}"/>'
        f'<path d="M{x} {y - 10.5}h11l-5.5 6z" fill="{INK}"/>'
        + text(left + width / 2, y - 19, 13, labels[day], CARD, 'text-anchor="middle"') + "</g>"
    )
cycle = TIP_SECONDS * max(len(busiest), 1)
legend = "".join(
    f'<rect x="{706 + i * 15}" y="209" width="{CELL}" height="{CELL}" rx="3" fill="{c}"/>'
    for i, c in enumerate(LEVELS)
)
title = f"{total[1]} contributions in the last year"
OUT.write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="850" height="240" viewBox="0 0 850 240" role="img" aria-labelledby="t" font-family="{FONT}"><title id="t">{title}</title>
<style>.w{{animation:w 7s ease-in-out infinite}}.t{{opacity:0;pointer-events:none;animation:t {cycle}s infinite}}.w rect:hover{{stroke:{INK};stroke-width:2}}svg:hover .t{{animation:none}}svg:hover .w{{animation:none}}@keyframes w{{0%,16%,100%{{opacity:1}}8%{{opacity:.35}}}}@keyframes t{{0%{{opacity:0}}2%,17%{{opacity:1}}20%,100%{{opacity:0}}}}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<rect x="1" y="1" width="848" height="238" rx="16" fill="{CARD}" stroke="{BORDER}"/>
{text(30, 46, 22, title, INK, 'font-weight="600"')}
{"".join(body)}
{text(700, 219, 13, "Less", MUTED, 'text-anchor="end"')}{legend}{text(786, 219, 13, "More", MUTED)}{callouts}
</svg>
''')
print(title, "|", len(levels), "days |", len(weeks), "weeks")

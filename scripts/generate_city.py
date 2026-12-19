#!/usr/bin/env python3
"""
Generates assets/charlie-city.svg: last year's contributions as an
isometric city. One building per day; height follows that day's count.

    GITHUB_USER=you GITHUB_TOKEN=... python scripts/generate_city.py

Without a token it draws sample data so you can preview the layout.
Hover works when the SVG is opened on its own (the README links to it);
inside the README itself GitHub shows it as a still image.
"""
import datetime as dt
import json
import math
import os
import random
import urllib.request
from pathlib import Path

from generate_header import esc, MONO, BG, EDGE, LABEL, TEXT, CYAN, AMBER
from generate_about import pixel_text, compact

ROOT = Path(__file__).resolve().parent.parent
W, H = 1000, 500
SANS = "'Segoe UI','Inter','Helvetica Neue',Arial,sans-serif"

# isometric axes: one step along a week, one step along a weekday
UX, UY = 10.6, 4.4
VX, VY = -7.2, 4.2
OX, OY = 392, 170          # where week 0 / Sunday sits
MAX_H = 118
FOOT = 0.78                # building footprint inside its cell

# body colours by intensity tier (top face); sides are shaded from these
TIERS = ["#1C3A80", "#2F6BD6", "#4A98EA", "#6FC3F6", CYAN]
EMPTY = "#13234A"


# ------------------------------------------------------------ data
def fetch(user, token):
    q = {"query": """query($l:String!){user(login:$l){contributionsCollection{
          contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}""",
         "variables": {"l": user}}
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps(q).encode(),
                                 headers={"Authorization": f"Bearer {token}", "User-Agent": "charlie-city"})
    with urllib.request.urlopen(req, timeout=30) as r:
        cal = json.loads(r.read())["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [[(d["date"], d["contributionCount"]) for d in w["contributionDays"]] for w in cal["weeks"]]


def sample():
    rnd = random.Random(42)
    end = dt.date.today()
    start = end - dt.timedelta(days=364)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)   # back to Sunday
    weeks, day, wk = [], start, []
    while day <= end:
        t = (day - start).days / 365
        base = 3 + 9 * (0.5 + 0.5 * math.sin(t * 9)) + 10 * t
        weekend = day.weekday() >= 5
        n = 0 if rnd.random() < (0.45 if weekend else 0.12) else int(rnd.expovariate(1 / base))
        if rnd.random() < 0.02:
            n += rnd.randint(30, 70)
        wk.append((day.isoformat(), n))
        if len(wk) == 7:
            weeks.append(wk)
            wk = []
        day += dt.timedelta(days=1)
    if wk:
        weeks.append(wk)
    return weeks


def summarise(weeks):
    days = [d for w in weeks for d in w]
    total = sum(c for _, c in days)
    active = sum(1 for _, c in days if c)
    best = max(days, key=lambda d: d[1])
    streak = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        streak = max(streak, run)
    return total, active, best, streak


# ------------------------------------------------------------ geometry
def shade(hex_, f):
    h = hex_.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"#{round(r * f):02x}{round(g * f):02x}{round(b * f):02x}"


def pt(w, d, z=0.0):
    return OX + w * UX + d * VX, OY + w * UY + d * VY - z


def poly(points, fill):
    return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in points)}" fill="{fill}"/>'


def nice_date(iso):
    d = dt.date.fromisoformat(iso)
    return d.strftime("%a, %b ") + str(d.day) + d.strftime(", %Y")


def city(weeks):
    peak = max((c for w in weeks for _, c in w), default=1) or 1
    cells = [(wi, di, date, c) for wi, w in enumerate(weeks) for di, (date, c) in enumerate(w)]
    cells.sort(key=lambda t: (t[0] + t[1], t[0]))  # back to front

    nw = len(weeks)
    floor = [pt(-.6, -.6), pt(nw + .4, -.6), pt(nw + .4, 7.6), pt(-.6, 7.6)]
    out = [poly(floor, "#0A1636"),
           f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in floor)}" fill="none" stroke="#1E3366"/>']
    tips, css = [], []
    pad = (1 - FOOT) / 2
    for idx, (wi, di, date, c) in enumerate(cells):
        x0, x1, y0, y1 = wi + pad, wi + 1 - pad, di + pad, di + 1 - pad
        if c == 0:
            h, top = 1.5, EMPTY
        else:
            h = 5 + MAX_H * math.sqrt(c / peak)
            tier = min(len(TIERS) - 1, int(4.999 * math.sqrt(c / peak)))
            top = AMBER if c == peak else TIERS[tier]
        bid = f"b{idx}"
        front = [pt(x0, y1), pt(x1, y1), pt(x1, y1, h), pt(x0, y1, h)]
        right = [pt(x1, y0), pt(x1, y1), pt(x1, y1, h), pt(x1, y0, h)]
        roof = [pt(x0, y0, h), pt(x1, y0, h), pt(x1, y1, h), pt(x0, y1, h)]
        label = f"{c} contribution{'s' if c != 1 else ''} on {nice_date(date)}"
        out.append(f'<g class="b" id="{bid}"><title>{esc(label)}</title>'
                   f'{poly(front, shade(top, .62))}{poly(right, shade(top, .42))}{poly(roof, top)}</g>')

        # tooltip, drawn in a top layer and shown via :has() on hover
        tx, ty = pt(wi + .5, di + .5, h)
        line1, line2 = f"{c} contribution{'s' if c != 1 else ''}", nice_date(date)
        tw = max(len(line1), len(line2)) * 7 + 22
        bx = min(max(tx - tw / 2, 30), W - 30 - tw)
        by = max(ty - 56, 28)
        tips.append(
            f'<g class="tip" id="t{idx}"><rect x="{bx:.1f}" y="{by:.1f}" width="{tw}" height="42" rx="7" '
            f'fill="#050A18" stroke="{CYAN}" stroke-opacity=".6"/>'
            f'<text x="{bx + 11:.1f}" y="{by + 18:.1f}" class="t1">{esc(line1)}</text>'
            f'<text x="{bx + 11:.1f}" y="{by + 33:.1f}" class="t2">{esc(line2)}</text>'
            f'<line x1="{tx:.1f}" y1="{by + 42:.1f}" x2="{tx:.1f}" y2="{ty - 2:.1f}" stroke="{CYAN}" stroke-opacity=".5"/></g>')
        css.append(f"svg:has(#{bid}:hover) #t{idx}")
    return "".join(out), "".join(tips), ",".join(css) + "{opacity:1}"


# ------------------------------------------------------------ build
def build(weeks, live):
    total, active, best, streak = summarise(weeks)
    buildings, tips, tip_css = city(weeks)
    updated = dt.date.today().isoformat()
    stats = [("active days", f"{active}"), ("busiest day", f"{best[1]}"), ("longest streak", f"{streak} days")]
    stat_svg = "".join(
        f'<text x="62" y="{258 + i * 26}" class="sk">{esc(k)}</text>'
        f'<text x="196" y="{258 + i * 26}" class="sv">{esc(v)}</text>' for i, (k, v) in enumerate(stats))
    note = "" if live else ' <tspan fill="' + AMBER + '">sample data</tspan>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Contribution city: {total} contributions in the last year">
<title>Contribution city</title>
<defs>
  <linearGradient id="bgc" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#070C1A"/><stop offset="1" stop-color="#0C1A42"/></linearGradient>
  <radialGradient id="glow" cx=".62" cy=".55" r=".55"><stop offset="0" stop-color="#1D4BD1" stop-opacity=".28"/><stop offset="1" stop-color="#1D4BD1" stop-opacity="0"/></radialGradient>
  <pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="#0D1630"/></pattern>
  <clipPath id="cc"><rect x="20" y="20" width="{W - 40}" height="{H - 40}" rx="22"/></clipPath>
</defs>
<style>
  text{{font-family:{MONO}}}
  .hd{{font-size:12px;letter-spacing:2.4px;fill:{CYAN}}}
  .sub{{font-family:{SANS};font-size:14px;font-weight:600;fill:#C9D6F5}}
  .sk{{font-size:12px;fill:{LABEL}}}
  .sv{{font-size:12px;font-weight:700;fill:{TEXT}}}
  .ft{{font-size:10.5px;fill:{LABEL}}}
  .t1{{font-size:12px;font-weight:700;fill:#FFFFFF}}
  .t2{{font-size:10.5px;fill:#9FB0D8}}
  .tip{{opacity:0;pointer-events:none;transition:opacity .12s}}
  .b polygon{{transition:filter .12s}}
  .b:hover polygon{{filter:brightness(1.45)}}
  {tip_css}
</style>
<rect width="{W}" height="{H}" fill="{BG}"/>
<g clip-path="url(#cc)">
  <rect x="20" y="20" width="{W - 40}" height="{H - 40}" fill="url(#bgc)"/>
  <rect x="20" y="20" width="{W - 40}" height="{H - 40}" fill="url(#grid)" opacity=".6"/>
  <rect x="20" y="20" width="{W - 40}" height="{H - 40}" fill="url(#glow)"/>
  {buildings}
</g>
<rect x="20.5" y="20.5" width="{W - 41}" height="{H - 41}" rx="22" fill="none" stroke="{EDGE}"/>

<text x="62" y="78" class="hd">CONTRIBUTION CITY</text>
{pixel_text(compact(total), 62, 102, 7, "#FFFFFF")}
<text x="62" y="186" class="sub">contributions in the last year</text>
<line x1="62" y1="216" x2="268" y2="216" stroke="{EDGE}"/>
{stat_svg}

<text x="62" y="{H - 48}" class="ft">hover a building to see its day{note}</text>
<text x="{W - 52}" y="{H - 48}" class="ft" text-anchor="end">updated {updated}</text>
{tips}
</svg>
'''


def write(weeks, live):
    out = ROOT / "assets" / "charlie-city.svg"
    out.write_text(build(weeks, live), encoding="utf-8")
    return out


def main():
    user, token = os.environ.get("GITHUB_USER"), os.environ.get("GITHUB_TOKEN")
    weeks, live = None, False
    if user and token:
        try:
            weeks, live = fetch(user, token), True
        except Exception as e:
            print(f"contribution fetch failed, drawing sample data: {e}")
    if weeks is None:
        weeks = sample()
    out = ROOT / "assets" / "charlie-city.svg"
    out.write_text(build(weeks, live), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB, {'live' if live else 'sample'} data)")


if __name__ == "__main__":
    main()

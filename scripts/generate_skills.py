#!/usr/bin/env python3
"""
Generates assets/charlie-skills.svg: skills orbiting a dotted sun.

Each orbit is one discipline; each planet is one skill.
Edit ORBITS / COMETS below, then run:
    python scripts/generate_skills.py
"""
import json
import math
import random
from pathlib import Path

from generate_header import sphere, esc, MONO, BG, CARD, EDGE, LABEL, TEXT, CYAN, AMBER

ROOT = Path(__file__).resolve().parent.parent
W, H = 1000, 580
CX, CY = 500, 282

# (name, monogram, size) per orbit; orbit = (label, colour, rx, seconds per lap)
# orbit = (label, colour, rx, seconds per lap, planets)
# planet = (name, logo key in logos.json, planet colour, logo colour, radius)
ORBITS = [
    ("languages", "#FFB547", 168, 32, [
        ("Python", "python", "#3776AB", "#FFFFFF", 21),
        ("Rust", "rust", "#1F1A17", "#DEA584", 19),
    ]),
    ("agents & retrieval", "#8FE3FF", 242, 48, [
        ("LangGraph", "langgraph", "#1C3C3C", "#FFFFFF", 20),
        ("RAG", "rag", "#8FE3FF", "#06101F", 19),
        ("MCP", "mcp", "#2B2F3A", "#FFFFFF", 20),
        ("Langfuse", "langfuse", "#F4F6FB", None, 19),
    ]),
    ("ai stack", "#5B95FF", 316, 70, [
        ("Qdrant", "qdrant", "#DC244C", "#FFFFFF", 19),
        ("Hugging Face", "huggingface", "#FFD21E", "#1A1A1A", 19),
    ]),
    ("build & ship", "#C3B5FF", 392, 96, [
        ("FastAPI", "fastapi", "#009688", "#FFFFFF", 19),
        ("Claude Code", "claudecode", "#D97757", "#FFFFFF", 19),
        ("PostgreSQL", "postgresql", "#336791", "#FFFFFF", 19),
        ("AWS", "aws", "#232F3E", "#FF9900", 20),
        ("Docker", "docker", "#2496ED", "#FFFFFF", 19),
    ]),
]
LOGOS = json.loads((Path(__file__).resolve().parent / "logos.json").read_text())
TILT = 0.41  # ry = rx * TILT

# label, start, end, seconds to cross, seconds between passes
COMETS = []


def shade(hex_, f):
    h = hex_.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    if f >= 0:
        r, g, b = (round(c + (255 - c) * f) for c in (r, g, b))
    else:
        r, g, b = (round(c * (1 + f)) for c in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


def stars(seed=7, n=150):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        x, y = rnd.uniform(30, W - 30), rnd.uniform(30, H - 30)
        r = rnd.choice([.5, .6, .7, .8, 1.0, 1.3])
        o = rnd.uniform(.2, .8)
        tw = ' class="tw" style="animation-delay:-%.1fs"' % rnd.uniform(0, 4) if i % 7 == 0 else ""
        out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#DCE6FF" opacity="{o:.2f}"{tw}/>')
    return "".join(out)


def ellipse_path(rx, ry):
    return (f"M{CX + rx} {CY}A{rx} {ry} 0 1 1 {CX - rx} {CY}"
            f"A{rx} {ry} 0 1 1 {CX + rx} {CY}")


def planets():
    defs, rings, bodies = [], [], []
    for oi, (label, col, rx, lap, items) in enumerate(ORBITS):
        ry = rx * TILT
        pid = f"o{oi}"
        defs.append(f'<path id="{pid}" d="{ellipse_path(rx, ry)}"/>')
        rings.append(f'<ellipse cx="{CX}" cy="{CY}" rx="{rx}" ry="{ry:.1f}" fill="none" '
                     f'stroke="{col}" stroke-opacity=".28" stroke-dasharray="2 5"/>')
        offset = oi * 0.13
        for pi, (name, key, bg, fg, r) in enumerate(items):
            frac = (pi / len(items) + offset) % 1
            logo = LOGOS[key]
            s = r * 1.15 / 24  # logo spans ~58% of the planet
            if logo["kind"] == "stroke":
                paint = f'fill="none" stroke="{fg}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
            elif logo["kind"] == "color":
                paint = ""
            else:
                paint = f'fill="{fg}"'
            icon = (f'<g transform="translate({-12 * s:.2f} {-12 * s:.2f}) scale({s:.3f})" {paint}>'
                    f'{logo["body"]}</g>')
            moon = ""
            if pi == 0 and oi > 0:
                moon = (f'<g><animateTransform attributeName="transform" type="rotate" from="0" to="360" '
                        f'dur="{5 + oi}s" repeatCount="indefinite"/>'
                        f'<circle cx="{r + 7}" cy="0" r="2.2" fill="#E6ECFF"/></g>')
            bodies.append(
                f'<g><animateMotion dur="{lap}s" begin="-{frac * lap:.2f}s" repeatCount="indefinite">'
                f'<mpath href="#{pid}"/></animateMotion>'
                f'<circle r="{r + 6}" fill="{bg}" opacity=".18"/>'
                f'<circle r="{r}" fill="{bg}" stroke="#FFFFFF" stroke-opacity=".22"/>'
                f'{icon}'
                f'<circle r="{r}" fill="url(#gloss)"/>'
                f'{moon}'
                f'<text y="{r + 17}" text-anchor="middle" class="pl">{esc(name)}</text></g>'
            )
    return "".join(defs), "".join(rings), "".join(bodies)


def comets():
    css, out = [], []
    for i, (label, (x0, y0), (x1, y1), cross, gap) in enumerate(COMETS):
        total = cross + gap
        end = cross / total * 100
        ang = math.atan2(y1 - y0, x1 - x0)
        tx, ty = -95 * math.cos(ang), -95 * math.sin(ang)
        css.append(
            f"@keyframes cm{i}{{0%{{transform:translate(0,0);opacity:0}}"
            f"{end * .12:.1f}%{{opacity:1}}{end * .8:.1f}%{{opacity:1}}"
            f"{end:.1f}%{{transform:translate({x1 - x0}px,{y1 - y0}px);opacity:0}}"
            f"100%{{transform:translate({x1 - x0}px,{y1 - y0}px);opacity:0}}}}"
            f".cm{i}{{animation:cm{i} {total}s linear infinite;animation-delay:{-i * 5}s}}"
        )
        out.append(
            f'<linearGradient id="ct{i}" gradientUnits="userSpaceOnUse" x1="{x0 + tx:.0f}" y1="{y0 + ty:.0f}" x2="{x0}" y2="{y0}">'
            f'<stop offset="0" stop-color="#DCE6FF" stop-opacity="0"/><stop offset="1" stop-color="#DCE6FF" stop-opacity=".85"/></linearGradient>'
            f'<g class="cm{i}"><line x1="{x0 + tx:.0f}" y1="{y0 + ty:.0f}" x2="{x0}" y2="{y0}" stroke="url(#ct{i})" stroke-width="1.6" stroke-linecap="round"/>'
            f'<circle cx="{x0}" cy="{y0}" r="3.4" fill="#FFFFFF"/>'
            f'<text x="{x0 + 10}" y="{y0 - 6}" class="cl">{esc(label)}</text></g>'
        )
    return "".join(css), "".join(out)


def legend():
    parts, x = [], 52
    for label, col, *_ in ORBITS:
        parts.append(f'<circle cx="{x + 4}" cy="{H - 47}" r="4" fill="{col}"/>'
                     f'<text x="{x + 14}" y="{H - 43}" class="lg">{esc(label)}</text>')
        x += 24 + len(label) * 7.2
    return "".join(parts)


def build():
    sun_css, sun_dots = sphere(CX, CY, 40, period=10, count=22, lat_step=15, dot_scale=.7)
    pdefs, rings, bodies = planets()
    ccss, cbody = comets()
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Skills: {esc(", ".join(p[0] for o in ORBITS for p in o[4]))}">
<title>Skills</title>
<defs>
  {pdefs}
  <radialGradient id="gloss" cx=".32" cy=".25" r=".8"><stop offset="0" stop-color="#FFFFFF" stop-opacity=".28"/><stop offset=".5" stop-color="#FFFFFF" stop-opacity="0"/><stop offset="1" stop-color="#000000" stop-opacity=".25"/></radialGradient>
  <radialGradient id="corona"><stop offset="0" stop-color="#FFC970" stop-opacity=".38"/><stop offset=".35" stop-color="#FFB547" stop-opacity=".14"/><stop offset="1" stop-color="#FFB547" stop-opacity="0"/></radialGradient>
  <radialGradient id="core"><stop offset="0" stop-color="#1B3A8A"/><stop offset="1" stop-color="#081430"/></radialGradient>
  <clipPath id="card"><rect x="20" y="20" width="{W - 40}" height="{H - 40}" rx="22"/></clipPath>
</defs>
<style>
  text{{font-family:{MONO}}}
  .hd{{font-size:12px;letter-spacing:2.4px;fill:#C9D6F5}}
  .pl{{font-size:11px;font-weight:700;fill:{TEXT}}}
  .cl{{font-size:11.5px;fill:{TEXT}}}
  .lg{{font-size:11px;fill:{LABEL}}}
  .key{{font-size:11px;fill:#9FB0D8}}
  .tw{{animation:tw 3.6s ease-in-out infinite}}
  .pulse{{transform-origin:{CX}px {CY}px;animation:pulse 5s ease-in-out infinite}}
  @keyframes tw{{0%,100%{{opacity:.15}}50%{{opacity:1}}}}
  @keyframes pulse{{0%,100%{{transform:scale(1)}}50%{{transform:scale(1.08)}}}}
  {sun_css}
  {ccss}
  @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<rect width="{W}" height="{H}" fill="{BG}"/>
<rect x="20.5" y="20.5" width="{W - 41}" height="{H - 41}" rx="22" fill="#03060F" stroke="{EDGE}"/>
<g clip-path="url(#card)">
  {stars()}
  <circle cx="{CX}" cy="{CY}" r="150" fill="url(#corona)" class="pulse"/>
  {rings}
  {cbody}
  <circle cx="{CX}" cy="{CY}" r="46" fill="url(#core)"/>
  <circle cx="{CX}" cy="{CY}" r="47" fill="none" stroke="#FFB547" stroke-opacity=".55" stroke-width="1.5"/>
  <g transform="rotate(-16 {CX} {CY})">{sun_dots}</g>
  {bodies}
</g>
<text x="52" y="62" class="hd">SKILL SYSTEM</text>
{legend()}
<text x="{W - 52}" y="{H - 43}" text-anchor="end" class="key">planets = skills · orbits = disciplines</text>
</svg>
'''


def main():
    out = ROOT / "assets" / "charlie-skills.svg"
    out.write_text(build(), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size/1024:.1f} KB)")


if __name__ == "__main__":
    main()

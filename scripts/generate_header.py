#!/usr/bin/env python3
"""
Generates assets/charlie-header.svg: the animated hero card for the README.

Edit CONFIG below, then run:
    python scripts/generate_header.py

"""
import math
from pathlib import Path

CONFIG = {
    "name": "CHARLIE",
    "handle": "@charlie",
    "greeting": "HELLO, WORLD. I'M",
    "tagline": "Python / TypeScript / AI Agents",
    "location": "Planet Earth, Milky Way",
    "header_left": "CHARLIE / LIVING IDENTITY",
    "footer": "systems online",
}

W, H = 1000, 400
MONO = "'JetBrains Mono','SFMono-Regular',Consolas,Menlo,'Liberation Mono',monospace"

# palette
BG = "#060A16"
CARD = "#070C1A"
EDGE = "#1A2646"
GRID = "#0D1630"
LABEL = "#6C7BA3"
BLUE = "#2F6BFF"
TEXT = "#E6ECFF"
MUTED = "#5B78B4"
CYAN = "#8FE3FF"
DEEP = "#16306A"
AMBER = "#FFB547"

# 5x7 dot-matrix glyphs
GLYPHS = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11100 10010 10001 10001 10001 10010 11100",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 10001 11001 10101 10011 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 10101 01010",
    "X": "10001 10001 01010 00100 01010 10001 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------------------------------------------------------------- pieces
def dot_matrix_name(text, x0, y0, cell):
    """Each lit cell is a 2x2 halftone cluster; unlit cells keep a faint dot."""
    lit, ghost = [], []
    cx = x0
    sub = cell / 2
    r = sub * 0.36
    for ch in text.upper():
        rows = GLYPHS.get(ch, GLYPHS[" "]).split()
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                px, py = cx + rx * cell, y0 + ry * cell
                if bit == "1":
                    for sx in (0, 1):
                        for sy in (0, 1):
                            lit.append(f'<circle cx="{px + sub*sx + sub/2:.1f}" cy="{py + sub*sy + sub/2:.1f}" r="{r:.2f}"/>')
                else:
                    ghost.append(f'<circle cx="{px + cell/2:.1f}" cy="{py + cell/2:.1f}" r="1.1"/>')
        cx += 6 * cell
    width = cx - x0 - cell
    return "".join(ghost), "".join(lit), width


def sphere(cx, cy, R, period=14.0, count=46, lat_step=9, dot_scale=1.0):
    """
    Orthographic sphere spinning on its vertical axis, done with CSS only.
    Every dot on a latitude ring moves x = -a*cos(wt + phase); easeInOutSine
    with alternate direction traces that sine exactly. Depth (front/back)
    is the same wave a quarter period later, mapped to opacity and colour.
    """
    half = period / 2
    css, dots = [], []
    ease = "cubic-bezier(.37,0,.63,1)"
    css.append(
        f".d{{animation:dep {half}s {ease} infinite alternate both}}"
        f".dg{{animation-duration:{half}s;animation-timing-function:{ease};"
        f"animation-iteration-count:infinite;animation-direction:alternate;animation-fill-mode:both}}"
        f"@keyframes dep{{from{{opacity:.3;fill:{DEEP}}}to{{opacity:1;fill:{CYAN}}}}}"
        f"@keyframes depA{{from{{opacity:.3;fill:#5A3A12}}to{{opacity:1;fill:{AMBER}}}}}"
    )
    ring = 0
    for lat in range(-81, 82, lat_step):
        a = R * math.cos(math.radians(lat))
        y = cy - R * math.sin(math.radians(lat))
        css.append(f"@keyframes x{ring}{{from{{transform:translateX({-a:.2f}px)}}to{{transform:translateX({a:.2f}px)}}}}")
        n = max(6, round(count * math.cos(math.radians(lat))))
        size = (1.25 + 1.0 * math.cos(math.radians(lat))) * dot_scale
        for i in range(n):
            frac = i / n
            amber = frac < 1 / n + 1e-9 or (abs(lat) < 30 and i % 11 == 0 and lat % 2)
            delay = -frac * period
            dots.append(
                f'<g class="dg" style="animation-name:x{ring};animation-delay:{delay:.3f}s">'
                f'<circle class="d" cx="{cx}" cy="{y:.1f}" r="{size:.2f}" '
                f'style="animation-delay:{delay + period/4:.3f}s'
                f'{";animation-name:depA" if amber else ""}"/></g>'
            )
        ring += 1
    return "".join(css), "".join(dots)


def hud(cx, cy, R):
    parts = []
    # outer ring and soft halo
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{R+30}" fill="none" stroke="#24345E" stroke-width="1"/>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{R+4}" fill="url(#halo)"/>')
    # tick marks
    ticks = []
    for i in range(120):
        ang = math.radians(i * 3)
        long_ = i % 10 == 0
        r1, r2 = R + 40, R + (48 if long_ else 43)
        ticks.append(f'M{cx + r1*math.cos(ang):.1f} {cy + r1*math.sin(ang):.1f}L{cx + r2*math.cos(ang):.1f} {cy + r2*math.sin(ang):.1f}')
    parts.append(f'<g class="spin-slow"><path d="{"".join(ticks)}" stroke="#2A3D6C" stroke-width="1"/></g>')

    def arc(r, a0, a1):
        x0, y0 = cx + r*math.cos(math.radians(a0)), cy + r*math.sin(math.radians(a0))
        x1, y1 = cx + r*math.cos(math.radians(a1)), cy + r*math.sin(math.radians(a1))
        large = 1 if (a1 - a0) % 360 > 180 else 0
        return f'M{x0:.1f} {y0:.1f}A{r} {r} 0 {large} 1 {x1:.1f} {y1:.1f}'

    parts.append(f'<g class="spin-cw"><path d="{arc(R+18, 200, 290)}{arc(R+18, 20, 70)}" '
                 f'fill="none" stroke="{BLUE}" stroke-width="2" stroke-linecap="round" opacity=".8"/></g>')
    parts.append(f'<g class="spin-ccw"><path d="{arc(R+52, 120, 160)}{arc(R+52, 300, 318)}" '
                 f'fill="none" stroke="{AMBER}" stroke-width="1.5" stroke-linecap="round" opacity=".7"/></g>')
    # scanner sweep
    parts.append(f'<g class="spin-scan"><path d="M{cx} {cy}L{cx + R + 30} {cy}A{R+30} {R+30} 0 0 0 '
                 f'{cx + (R+30)*math.cos(math.radians(-28)):.1f} {cy + (R+30)*math.sin(math.radians(-28)):.1f}Z" '
                 f'fill="url(#sweep)"/></g>')
    return "".join(parts)


# ---------------------------------------------------------------- build
def build():
    c = CONFIG
    scx, scy, R = 752, 200, 118
    sphere_css, sphere_dots = sphere(scx, scy, R)
    ghost, lit, name_w = dot_matrix_name(c["name"], 72, 148, 11)

    shine_w = name_w + 400
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(c["name"])}: {esc(c["tagline"])}">
<title>{esc(c["name"])}</title>
<defs>
  <pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="{GRID}" stroke-width="1"/></pattern>
  <radialGradient id="halo"><stop offset="0" stop-color="#1D4BD1" stop-opacity=".22"/><stop offset=".7" stop-color="#1D4BD1" stop-opacity=".06"/><stop offset="1" stop-color="#1D4BD1" stop-opacity="0"/></radialGradient>
  <radialGradient id="vignette" cx=".72" cy=".42" r=".7"><stop offset="0" stop-color="#0B1838"/><stop offset="1" stop-color="{CARD}"/></radialGradient>
  <linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{BLUE}" stop-opacity="0"/><stop offset="1" stop-opacity=".07" stop-color="{BLUE}"/></linearGradient>
  <linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="-300" y1="0" x2="0" y2="0">
    <stop offset="0" stop-color="#C9D6F5"/><stop offset=".5" stop-color="#FFFFFF"/><stop offset=".56" stop-color="{CYAN}"/><stop offset="1" stop-color="#C9D6F5"/>
    <animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="{shine_w} 0" dur="6s" repeatCount="indefinite"/>
  </linearGradient>
  <clipPath id="cardclip"><rect x="20" y="20" width="{W-40}" height="{H-40}" rx="22"/></clipPath>
</defs>
<style>
  text{{font-family:{MONO}}}
  .lbl{{font-size:10.5px;letter-spacing:2.6px;fill:{LABEL}}}
  .eyebrow{{font-size:11px;letter-spacing:3.4px;fill:{BLUE}}}
  .tag{{font-size:16px;font-weight:700;fill:{TEXT}}}
  .loc{{font-size:11.5px;fill:{MUTED}}}
  .foot{{font-size:10px;fill:{LABEL};letter-spacing:1px}}
  .spin-slow{{transform-origin:{scx}px {scy}px;animation:rot 90s linear infinite}}
  .spin-cw{{transform-origin:{scx}px {scy}px;animation:rot 18s linear infinite}}
  .spin-ccw{{transform-origin:{scx}px {scy}px;animation:rot 26s linear infinite reverse}}
  .spin-scan{{transform-origin:{scx}px {scy}px;animation:rot 6s linear infinite}}
  .blink{{animation:blink 2.4s ease-in-out infinite}}
  .caret{{animation:caret 1.1s steps(1) infinite}}
  @keyframes rot{{to{{transform:rotate(360deg)}}}}
  @keyframes blink{{0%,100%{{opacity:.25}}50%{{opacity:1}}}}
  @keyframes caret{{50%{{opacity:0}}}}
  {sphere_css}
  @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<rect width="{W}" height="{H}" fill="{BG}"/>
<g clip-path="url(#cardclip)">
  <rect x="20" y="20" width="{W-40}" height="{H-40}" fill="url(#vignette)"/>
  <rect x="20" y="20" width="{W-40}" height="{H-40}" fill="url(#grid)" opacity=".7"/>
</g>
<rect x="20.5" y="20.5" width="{W-41}" height="{H-41}" rx="22" fill="none" stroke="{EDGE}"/>

<text x="72" y="66" class="lbl">{esc(c["header_left"])}</text>
<text x="{W-72}" y="66" class="lbl" text-anchor="end" style="letter-spacing:.5px">{esc(c["handle"])}</text>

<text x="72" y="130" class="eyebrow">{esc(c["greeting"])}<tspan class="caret" fill="{CYAN}"> _</tspan></text>
<g fill="#16234A">{ghost}</g>
<g fill="url(#shine)">{lit}</g>

<text x="72" y="280" class="tag">{esc(c["tagline"])}</text>
<text x="72" y="308" class="loc">{esc(c["location"])}</text>

{hud(scx, scy, R)}
<g transform="rotate(-16 {scx} {scy})">{sphere_dots}</g>
<circle cx="{scx}" cy="{scy}" r="3" fill="{CYAN}" class="blink"/>

<text x="{W-72}" y="{H-46}" class="foot" text-anchor="end">{esc(c["footer"])}</text>
</svg>
'''


def main():
    out = Path(__file__).resolve().parent.parent / "assets" / "charlie-header.svg"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size/1024:.1f} KB)")


if __name__ == "__main__":
    main()

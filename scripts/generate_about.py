#!/usr/bin/env python3
"""
Generates assets/charlie-about.svg: the About card and the stats strip.

Edit ABOUT below, then run:
    python scripts/generate_about.py

Avatar: drop a square photo at assets/avatar.png (needs `pip install pillow`)
and it is pixelated into the frame. Without one, a pixel-art orb is drawn.
"""
import math
from pathlib import Path

from generate_header import GLYPHS, esc, MONO, CARD, EDGE, CYAN, DEEP, AMBER, BLUE, TEXT, LABEL

ABOUT = {
    "name": "Charlie",
    "bio": "I build things that think, then I teach them to explain themselves. "
           "Currently wiring agents, retrieval and evals into one system.",
    "meta": ["status: online"],
    # Fallback only: the workflow replaces these with live numbers from GitHub.
    "stats": [
        ("Commits", 3300),
        ("Pull reqs", 480),
        ("Stars", 1280),
        ("Best streak", "26D"),
    ],
}

ROOT = Path(__file__).resolve().parent.parent
W = 1000
SANS = "'Segoe UI','Inter','Helvetica Neue',Arial,sans-serif"

EXTRA = {
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111",
    "3": "11111 00010 00100 00010 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    ".": "00 00 00 00 00 11 11",
    "+": "00000 00100 00100 11111 00100 00100 00000",
}
FONT = {**GLYPHS, **EXTRA}


def compact(v):
    if isinstance(v, str):
        return v
    for div, suf in ((1_000_000, "M"), (1_000, "K")):
        if v >= div:
            s = f"{v/div:.1f}".rstrip("0").rstrip(".")
            return s + suf
    return str(v)


def pixel_text(text, x, y, px, fill):
    """Blocky pixel font; adjacent lit cells merge into one path."""
    d, cx = [], x
    for ch in text.upper():
        rows = FONT.get(ch, FONT[" "]).split()
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    d.append(f"M{cx + rx*px:g} {y + ry*px:g}h{px}v{px}h-{px}z")
        cx += (len(rows[0]) + 1) * px
    return f'<path fill="{fill}" d="{"".join(d)}"/>'


def wrap(text, n):
    lines, cur = [], ""
    for w in text.split():
        if len(cur) + len(w) + 1 > n and cur:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + [cur]


def avatar(x, y, size, cells=26):
    cs = size / cells
    out = [f'<rect x="{x}" y="{y}" width="{size}" height="{size}" fill="#0B1838"/>']
    photo = ROOT / "assets" / "avatar.png"
    if photo.exists():
        try:
            from PIL import Image
            img = Image.open(photo).convert("RGB").resize((cells, cells), Image.BOX)
            img = img.quantize(colors=24).convert("RGB")
            for j in range(cells):
                for i in range(cells):
                    r, g, b = img.getpixel((i, j))
                    out.append(f'<rect x="{x+i*cs:.2f}" y="{y+j*cs:.2f}" width="{cs+.3:.2f}" height="{cs+.3:.2f}" fill="#{r:02x}{g:02x}{b:02x}"/>')
            return "".join(out)
        except ImportError:
            print("pillow not installed; drawing the orb instead")
    # pixel-art holo globe: shaded body, bright lat/long grid, one amber meridian
    body = ["#08132E", "#0C1C44", "#10275C", "#163374", "#1C3F8C"]
    grid = ["#1F4FA8", "#2F6FD0", "#4A98EA", "#6FC3F6", CYAN]
    c, r = cells / 2, cells / 2 - 1
    lx, ly, lz = -0.45, -0.55, 0.7
    for j in range(cells):
        for i in range(cells):
            dx, dy = (i + .5 - c) / r, (j + .5 - c) / r
            q = dx*dx + dy*dy
            if q > 1:
                continue
            dz = math.sqrt(1 - q)
            light = max(0, dx*lx + dy*ly + dz*lz)
            k = min(4, int(light * 5))
            lat = math.degrees(math.asin(dy))
            lon = math.degrees(math.atan2(dx, dz)) + 15
            on_lat = abs((lat + 90) % 30 - 15) > 11.8
            on_lon = abs(lon % 30 - 15) > 11.8
            col = grid[k] if (on_lat or on_lon) else body[k]
            if abs(lon - 45) < 4.5:
                col = AMBER
            if q > .86:
                col = grid[min(4, k + 1)]
            out.append(f'<rect x="{x+i*cs:.2f}" y="{y+j*cs:.2f}" width="{cs+.3:.2f}" height="{cs+.3:.2f}" fill="{col}"/>')
    return "".join(out)


def build(stats=None):
    a = ABOUT
    stats = stats or a["stats"]
    bio = wrap(a["bio"], 60)
    bio_svg = "".join(f'<tspan x="56" dy="{0 if i == 0 else 24}">{esc(l)}</tspan>' for i, l in enumerate(bio))
    meta_y = 140 + 24 * (len(bio) - 1) + 34
    card_h = meta_y + 38
    strip_y = card_h + 16
    strip_h = 92
    H = strip_y + strip_h + 2
    meta = f' <tspan fill="{EDGE}">·</tspan> '.join(esc(m) for m in a["meta"])

    av = 132
    avx, avy = W - 56 - av, (card_h - av) / 2

    colw = (W - 2 * 50) / len(stats)
    stat_svg = []
    for i, (label, val) in enumerate(stats):
        x = 50 + i * colw
        stat_svg.append(pixel_text(compact(val), x, strip_y + 18, 4, TEXT))
        stat_svg.append(pixel_text(label, x, strip_y + 60, 2, LABEL))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="About {esc(a["name"])}">
<title>About {esc(a["name"])}</title>
<style>
  .p{{font-family:{MONO};font-size:17px;fill:{CYAN}}}
  .n{{font-family:{SANS};font-size:30px;font-weight:800;fill:#FFFFFF;letter-spacing:-.3px}}
  .b{{font-family:{SANS};font-size:16.5px;fill:#C9D6F5}}
  .m{{font-family:{MONO};font-size:12px;fill:{LABEL}}}
  .caret{{animation:caret 1.1s steps(1) infinite}}
  @keyframes caret{{50%{{opacity:0}}}}
  @media (prefers-reduced-motion:reduce){{.caret{{animation:none}}}}
</style>
<rect x=".5" y=".5" width="{W-1}" height="{card_h}" rx="16" fill="{CARD}" stroke="{EDGE}"/>
<text x="56" y="62" class="p">&gt; ABOUT<tspan class="caret">_</tspan></text>
<text x="56" y="104" class="n">{esc(a["name"])}</text>
<text y="140" class="b">{bio_svg}</text>
<text x="56" y="{meta_y}" class="m">{meta}</text>
<rect x="{avx-5}" y="{avy-5}" width="{av+10}" height="{av+10}" fill="none" stroke="#F2F5FF" stroke-width="3"/>
{avatar(avx, avy, av)}

<rect x=".5" y="{strip_y+.5}" width="{W-1}" height="{strip_h}" rx="16" fill="{CARD}" stroke="{EDGE}"/>
{"".join(stat_svg)}
</svg>
'''


def write(stats=None):
    out = ROOT / "assets" / "charlie-about.svg"
    out.write_text(build(stats), encoding="utf-8")
    return out


def main():
    out = write()
    print(f"wrote {out} ({out.stat().st_size/1024:.1f} KB)")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Generates assets/projects/mission-XX.svg: one card per project.

Live mode (the workflow): your pinned repos, or your top repos by stars if
nothing is pinned, with real stars, forks, language and each repo's social
preview image. The README's project block is rewritten to match.

Offline (no token): the placeholder PROJECTS below are drawn instead.
A file at assets/previews/<repo-name>.png overrides a repo's picture.
"""
import base64
import io
import json
import re
import urllib.request
from pathlib import Path

from generate_header import esc, MONO, CYAN, AMBER, TEXT
from generate_about import compact, wrap

ROOT = Path(__file__).resolve().parent.parent
LOGOS = json.loads((Path(__file__).resolve().parent / "logos.json").read_text())

# Placeholder projects, used only when no GitHub data is available.
PROJECTS = [
    {"slug": "nebula-rag", "desc": "Hybrid retrieval engine that grades its own answers.",
     "stars": 1200, "forks": 140, "lang": ("Python", "python", "#3776AB"),
     "preview": "terminal", "headline": "Hybrid retrieval, graded",
     "url": "https://github.com/YOUR_GITHUB_USERNAME/nebula-rag"},
    {"slug": "sentinel-mcp", "desc": "Checks every MCP tool call before an agent runs it.",
     "stars": 860, "forks": 72, "lang": ("Rust", "rust", "#1F1A17"),
     "preview": "graph", "headline": "Tool calls, guarded",
     "url": "https://github.com/YOUR_GITHUB_USERNAME/sentinel-mcp"},
    {"slug": "trace-lens", "desc": "Shows why an LLM answer failed, step by step.",
     "stars": 640, "forks": 51, "lang": ("TypeScript", "typescript", "#3178C6"),
     "preview": "dashboard", "headline": "Every failure, explained",
     "url": "https://github.com/YOUR_GITHUB_USERNAME/trace-lens"},
    {"slug": "agent-forge", "desc": "Starts a production agent with evals from day one.",
     "stars": 410, "forks": 38, "lang": ("Python", "python", "#3776AB"),
     "preview": "chat", "headline": "Agents with a test suite",
     "url": "https://github.com/YOUR_GITHUB_USERNAME/agent-forge"},
]

W, H = 480, 220
SANS = "'Segoe UI','Inter','Helvetica Neue',Arial,sans-serif"
PX, PY, PW, PH = 284, 58, 170, 100  # preview box


def icon(key, x, y, size, color):
    logo = LOGOS[key]
    s = size / 24
    paint = (f'fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"'
             if logo["kind"] == "stroke" else f'fill="{color}"')
    return f'<g transform="translate({x} {y}) scale({s:.3f})" {paint}>{logo["body"]}</g>'


# ------------------------------------------------------------ mock-ups
def bars(x, y, widths, colors, h=3, gap=7):
    return "".join(f'<rect x="{x}" y="{y + i * gap}" width="{w}" height="{h}" rx="1.5" fill="{c}"/>'
                   for i, (w, c) in enumerate(zip(widths, colors)))


def mock(kind, headline):
    x, y, w, h = PX, PY, PW, PH
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#050913"/>']
    title = (f'<text x="{x + 10}" y="{y + 24}" class="mt">{esc(headline.split(",")[0])}{"," if "," in headline else ""}</text>'
             f'<text x="{x + 10}" y="{y + 36}" class="mt">{esc(headline.split(",")[1].strip()) if "," in headline else ""}</text>')
    if kind == "terminal":
        out.append(f'<rect x="{x + 84}" y="{y + 8}" width="{w - 92}" height="{h - 16}" rx="3" fill="#0B2A3A"/>')
        out.append(bars(x + 92, y + 16, [52, 40, 60, 34, 48, 56, 30, 44, 38],
                        [CYAN, "#5B95FF", CYAN, "#3A6FD0", CYAN, "#5B95FF", "#3A6FD0", CYAN, "#5B95FF"], 2.2, 7))
        out.append(f'<text x="{x + 10}" y="{y + 22}" class="mt">Hybrid</text><text x="{x + 10}" y="{y + 33}" class="mt">retrieval,</text>'
                   f'<text x="{x + 10}" y="{y + 44}" class="mt">graded</text>')
        out.append(f'<rect x="{x + 10}" y="{y + 56}" width="46" height="9" rx="2" fill="none" stroke="{CYAN}" stroke-width=".8"/>'
                   f'<text x="{x + 14}" y="{y + 63}" class="ms" fill="{CYAN}">acc 0.87</text>')
        out.append(bars(x + 10, y + 74, [60, 44, 52], ["#2A3D6C"] * 3, 2, 6))
        out.append(f'<rect x="{x + 132}" y="{y + 79}" width="4" height="7" fill="{CYAN}" class="caret"/>')
    elif kind == "graph":
        out.append(title)
        nodes = [(x + 40, y + 64), (x + 84, y + 52), (x + 84, y + 80), (x + 128, y + 66), (x + 150, y + 40)]
        edges = [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (1, 4)]
        for a, b in edges:
            out.append(f'<line x1="{nodes[a][0]}" y1="{nodes[a][1]}" x2="{nodes[b][0]}" y2="{nodes[b][1]}" stroke="#2F4F8F" stroke-width="1.2"/>')
        for i, (nx, ny) in enumerate(nodes):
            col = AMBER if i == 3 else CYAN
            out.append(f'<circle cx="{nx}" cy="{ny}" r="{6 if i == 3 else 4.5}" fill="#081430" stroke="{col}" stroke-width="1.4"/>')
        out.append(f'<text x="{x + 120}" y="{y + 86}" class="ms" fill="{AMBER}">blocked</text>')
    elif kind == "dashboard":
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="12" fill="#0B1530"/>')
        out += [f'<circle cx="{x + 8 + i * 7}" cy="{y + 6}" r="2" fill="{c}"/>' for i, c in enumerate(["#FF6B6B", AMBER, "#57D38C"])]
        out.append(f'<text x="{x + 10}" y="{y + 28}" class="mt">Every failure, explained</text>')
        steps = [("retrieve", 0.9, CYAN), ("rerank", 0.75, CYAN), ("ground", 0.32, AMBER), ("answer", 0.6, "#5B95FF")]
        for i, (lbl, v, c) in enumerate(steps):
            yy = y + 42 + i * 13
            out.append(f'<text x="{x + 10}" y="{yy + 6}" class="ms" fill="#8EA0CC">{lbl}</text>'
                       f'<rect x="{x + 52}" y="{yy}" width="104" height="7" rx="2" fill="#0E1A38"/>'
                       f'<rect x="{x + 52}" y="{yy}" width="{104 * v:.0f}" height="7" rx="2" fill="{c}"/>')
    else:  # chat
        out.append(title)
        out.append(f'<rect x="{x + 70}" y="{y + 48}" width="90" height="16" rx="6" fill="#1F4FA8"/>'
                   + bars(x + 78, y + 54, [70], ["#CFE0FF"], 2.5))
        out.append(f'<rect x="{x + 10}" y="{y + 70}" width="104" height="22" rx="6" fill="#0E1A38" stroke="#24345E"/>'
                   + bars(x + 18, y + 76, [84, 60], ["#8EA0CC", "#8EA0CC"], 2.5, 6))
        out.append(f'<rect x="{x + 120}" y="{y + 74}" width="40" height="12" rx="6" fill="none" stroke="#57D38C"/>'
                   f'<text x="{x + 127}" y="{y + 83}" class="ms" fill="#57D38C">eval ✓</text>')
    return "".join(out)


def preview(p):
    if p.get("image"):
        mime, data = p["image"]
        return (f'<image href="data:{mime};base64,{data}" x="{PX}" y="{PY}" width="{PW}" height="{PH}" '
                f'preserveAspectRatio="xMidYMid slice"/>')
    for ext, mime in (("png", "image/png"), ("jpg", "image/jpeg"), ("jpeg", "image/jpeg")):
        f = ROOT / "assets" / "previews" / f'{p["slug"]}.{ext}'
        if f.exists():
            data = base64.b64encode(f.read_bytes()).decode()
            return (f'<image href="data:{mime};base64,{data}" x="{PX}" y="{PY}" width="{PW}" height="{PH}" '
                    f'preserveAspectRatio="xMidYMid slice"/>')
    return mock(p["preview"], p["headline"])


def badge_icon(key, name, lx):
    if key in LOGOS:
        return icon(key, lx + 3, 176, 14, "#DEA584" if key == "rust" else "#FFFFFF")
    return (f'<text x="{lx + 10}" y="187" text-anchor="middle" style="font-family:{MONO};font-size:9px;'
            f'font-weight:800;fill:#FFFFFF">{esc(name[:2])}</text>')


# ------------------------------------------------------------ live repos
LANG_KEYS = {"Python": "python", "Rust": "rust", "TypeScript": "typescript"}
LANG_BG = {"Python": "#3776AB", "Rust": "#1F1A17", "TypeScript": "#3178C6"}
MOCKS = ["terminal", "graph", "dashboard", "chat"]


def fetch_image(url):
    """Download a repo's social preview and shrink it so the card stays small."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "charlie-profile"})
        raw = urllib.request.urlopen(req, timeout=20).read()
    except Exception as e:
        print(f"preview download failed ({e}); using a drawn mock-up")
        return None
    try:
        from PIL import Image
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        img.thumbnail((PW * 2, PW * 2))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=82)
        return "image/jpeg", base64.b64encode(buf.getvalue()).decode()
    except ImportError:
        return "image/png", base64.b64encode(raw).decode()


def from_repo(i, r):
    lang = r.get("primaryLanguage") or {"name": "Code", "color": "#5B6B92"}
    name = lang["name"]
    p = {
        "slug": r["name"],
        "desc": r.get("description") or "Mission briefing coming soon.",
        "stars": r["stargazerCount"], "forks": r["forkCount"],
        "lang": (name, LANG_KEYS.get(name), LANG_BG.get(name, lang.get("color") or "#5B6B92")),
        "preview": MOCKS[i % 4], "headline": r["name"].replace("-", " "),
        "url": r["url"],
    }
    local = [ROOT / "assets" / "previews" / f'{r["name"]}.{e}' for e in ("png", "jpg", "jpeg")]
    if not any(f.exists() for f in local) and r.get("openGraphImageUrl"):
        p["image"] = fetch_image(r["openGraphImageUrl"])
    return p


def write_cards(projects):
    out_dir = ROOT / "assets" / "projects"
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("mission-*.svg"):
        old.unlink()
    for i, p in enumerate(projects, 1):
        (out_dir / f"mission-{i:02d}.svg").write_text(card(i, p), encoding="utf-8")
    update_readme(projects)


def update_readme(projects):
    """Rewrite the block between the projects markers: two cards per row, each linked."""
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    start, end = "<!-- projects:start -->", "<!-- projects:end -->"
    if start not in text or end not in text:
        return
    rows = []
    for k in range(0, len(projects), 2):
        cells = []
        for i in range(k, min(k + 2, len(projects))):
            p = projects[i]
            img = (f'<img src="./assets/projects/mission-{i + 1:02d}.svg" '
                   f'alt="Mission {i + 1:02d}: {esc(p["slug"])}" width="49%" />')
            cells.append(f'  <a href="{p["url"]}">{img}</a>' if p.get("url", "").startswith("https://github.com/")
                         and "YOUR_GITHUB_USERNAME" not in p["url"] else f"  {img}")
        rows.append('<p align="center">\n' + "\n".join(cells) + "\n</p>")
    block = f"{start}\n" + "\n".join(rows) + f"\n{end}"
    readme.write_text(re.sub(re.escape(start) + ".*?" + re.escape(end), lambda _: block, text, flags=re.S),
                      encoding="utf-8")


# ------------------------------------------------------------ card
def card(i, p):
    lang_name, lang_key, lang_bg = p["lang"]
    lines = wrap(p["desc"], 28)
    desc = lines[:2]
    if len(lines) > 2:
        cut = desc[1][:25]
        desc[1] = (cut.rsplit(" ", 1)[0] if " " in cut else cut).rstrip(".,;:") + "…"
    name = p["slug"] if len(p["slug"]) <= 24 else p["slug"][:23] + "…"
    desc_svg = "".join(f'<tspan x="28" dy="{0 if j == 0 else 21}">{esc(l)}</tspan>' for j, l in enumerate(desc))
    stars, forks = compact(p["stars"]), compact(p["forks"])
    sx = 28
    fx = sx + 26 + len(stars) * 8.5 + 18
    lx = fx + 24 + len(forks) * 8.5 + 20
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Mission {i:02d}: {esc(p["slug"])}. {esc(p["desc"])}">
<title>{esc(p["slug"])}</title>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#070C1A"/><stop offset="1" stop-color="#0F2152"/></linearGradient>
  <clipPath id="pv"><rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="7"/></clipPath>
</defs>
<style>
  .lb{{font-family:{MONO};font-size:13px;font-weight:700;letter-spacing:2.6px;fill:{AMBER}}}
  .nm{{font-family:{MONO};font-size:17px;font-weight:700;fill:#FFFFFF}}
  .ds{{font-family:{SANS};font-size:14.5px;fill:#C9D6F5}}
  .st{{font-family:{MONO};font-size:12.5px;font-weight:700;fill:{TEXT}}}
  .mt{{font-family:{SANS};font-size:9px;font-weight:700;fill:#FFFFFF}}
  .ms{{font-family:{MONO};font-size:6.5px}}
  .caret{{animation:c 1.1s steps(1) infinite}}
  @keyframes c{{50%{{opacity:0}}}}
  @media (prefers-reduced-motion:reduce){{.caret{{animation:none}}}}
</style>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="16" fill="url(#bg)" stroke="#2A3B6E" stroke-width="1.5"/>
<text x="28" y="44" class="lb">MISSION {i:02d}</text>
<text x="28" y="84" class="nm">{esc(name)}</text>
<text y="114" class="ds">{desc_svg}</text>

{icon("star", sx, 176, 14, "#C9D6F5")}<text x="{sx + 20}" y="188" class="st">{stars}</text>
{icon("fork", fx, 176, 14, "#C9D6F5")}<text x="{fx + 20}" y="188" class="st">{forks}</text>
<rect x="{lx}" y="173" width="20" height="20" rx="3" fill="{lang_bg}"/>{badge_icon(lang_key, lang_name, lx)}
<text x="{lx + 28}" y="188" class="st">{esc(lang_name)}</text>

<g clip-path="url(#pv)">{preview(p)}</g>
<rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="7" fill="none" stroke="#2A3B6E"/>
</svg>
'''


def main():
    write_cards(PROJECTS)
    print(f"wrote {len(PROJECTS)} placeholder cards")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate Kasim Patel's contribution-squares GitHub profile SVGs.
Windows:  py generate.py            (optional: py generate.py --photo path\\to\\photo.jpg)
Needs: Python 3. Pillow optional (pixel portrait; falls back to a K monogram).
cairosvg optional (preview.png). No external resources in the SVGs.
Live data is fetched from public GitHub (contributions calendar, repos,
languages, commit/PR/issue search); on any failure the baked values below
(verified 2026-12-15) are used and a warning is printed. Use --offline to
skip fetching and use the baked values directly.
"""
import argparse, collections, datetime, html, json, os, random, re, sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
USER = "kpm1598"

# Baked fallback, verified 2026-12-15 from public GitHub:
# contributions calendar HTML (209 in last year), search API
# (author:kpm1598 commits/PRs/issues), repos API (18 repos, 12 stars),
# per-repo languages API byte totals across all 18 public owned repos.
STATS = {
    "contributions": 209, "commits": 147, "public_repos": 18, "stars": 12,
    "prs": 1, "issues": 0, "since": "Nov 2023", "generated": "15 Dec 2026",
}
LANG_BYTES = {"JavaScript": 536293, "HTML": 464489, "Python": 354327,
              "CSS": 144323, "Kotlin": 138050, "Java": 21727,
              "Batchfile": 1708, "Procfile": 58}
# Contribution levels 0-4, one char per day from 2025-12-14 (367 days).
CONTRIB_START = "2025-12-14"
CONTRIB_LEVELS = (
    "0000000000000000000000000000000000000000000000000000000000000000000000"
    "0000000000000000000000000000000000000000000000000000000000000000000000"
    "0000000000000000000000000000000000000000000000000000000000000000000000"
    "0000000000000000000000000000000000000000000000000000000000000000000000"
    "0000000000000000001201111101000000000000100111100001020242211000000000"
    "00000001100140100")

def _get(url, accept="application/vnd.github+json"):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0",
                                               "Accept": accept})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read()

def fetch_live():
    """Return (stats, lang_bytes, (start, levels)) or raise on any failure.
    All-or-nothing per dataset so partial/rate-limited data never renders."""
    stats = dict(STATS)
    page = _get(f"https://github.com/users/{USER}/contributions",
                "text/html").decode("utf-8", "replace")
    cells = sorted((d, int(l)) for d, l in
                   re.findall(r'data-date="([\d-]+)"[^>]*?data-level="(\d)"', page))
    tips = re.findall(r"<tool-tip[^>]*>([^<]+)</tool-tip>", page)
    total = sum(int(m.group(1)) for t in tips
                if (m := re.match(r"(\d+) contribution", t)))
    if len(cells) < 360 or not total:
        raise ValueError("contributions calendar parse failed")
    stats["contributions"] = total
    contrib = (cells[0][0], "".join(str(l) for _, l in cells))
    repos = json.loads(_get(f"https://api.github.com/users/{USER}/repos"
                            "?per_page=100&type=owner"))
    owned = [r for r in repos if not r["fork"]]
    stats["public_repos"] = len(repos)
    stats["stars"] = sum(r["stargazers_count"] for r in repos)
    langs = collections.Counter()
    for r in owned:  # raises on rate limit -> whole fetch falls back
        langs.update(json.loads(_get(r["languages_url"])))
    if not langs:
        raise ValueError("no language data")
    for key, q in (("commits", f"search/commits?q=author:{USER}"),
                   ("prs", f"search/issues?q=author:{USER}+type:pr"),
                   ("issues", f"search/issues?q=author:{USER}+type:issue")):
        stats[key] = json.loads(_get(f"https://api.github.com/{q}"))["total_count"]
    stats["generated"] = datetime.date.today().strftime("%d %b %Y")
    return stats, dict(langs), contrib

# Red contribution-square theme (Kasim's pick, like the reel's red portrait).
# "portrait" is a 9-step red ramp, darkest -> brightest, same in both themes
# so the face reads identically on dark and light backgrounds.
PORTRAIT_REDS = ["#20090c", "#3d0a0e", "#5c0f14", "#7f1d1d", "#991b1b",
                 "#b91c1c", "#dc2626", "#f87171", "#fca5a5"]
THEMES = {
    "dark":  dict(bg="#0d1117", panel="#161b22", border="#30363d", text="#e6edf3",
                  muted="#8b949e", accent="#ff7b72", portrait=PORTRAIT_REDS,
                  reds=["#2a1215", "#450a0a", "#7f1d1d", "#dc2626", "#f87171"]),
    "light": dict(bg="#ffffff", panel="#f6f8fa", border="#d0d7de", text="#1f2328",
                  muted="#656d76", accent="#b91c1c", portrait=PORTRAIT_REDS,
                  reds=["#f6e3e3", "#fecaca", "#f87171", "#dc2626", "#991b1b"]),
}
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

# 5x7 pixel font (only letters needed for the name + fallback monogram)
GLYPH = {
    "K": ["10001","10010","10100","11000","10100","10010","10001"],
    "A": ["01110","10001","10001","11111","10001","10001","10001"],
    "S": ["01111","10000","10000","01110","00001","00001","11110"],
    "I": ["01110","00100","00100","00100","00100","00100","01110"],
    "M": ["10001","11011","10101","10101","10001","10001","10001"],
    "P": ["11110","10001","10001","11110","10000","10000","10000"],
    "T": ["11111","00100","00100","00100","00100","00100","00100"],
    "E": ["11111","10000","10000","11110","10000","10000","11111"],
    "L": ["10000","10000","10000","10000","10000","10000","11111"],
    " ": ["00000"]*7,
}

def esc(s): return html.escape(str(s), quote=True)

def svg_open(w, h, t):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img">',
            "<style>"
            ".sq{transform-box:fill-box;transform-origin:center;animation:pop .45s both}"
            "@keyframes pop{from{opacity:0;transform:scale(.2)}to{opacity:1;transform:scale(1)}}"
            ".fade{animation:fade .7s both}"
            "@keyframes fade{from{opacity:0}to{opacity:1}}"
            f"text{{font-family:{FONT}}}"
            "</style>",
            f'<rect width="{w}" height="{h}" rx="14" fill="{t["bg"]}"/>',
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="13" fill="none" stroke="{t["border"]}"/>']

def sq(x, y, s, fill, delay, rx=2, opacity=None):
    o = f' opacity="{opacity}"' if opacity is not None else ""
    return (f'<rect class="sq" x="{x:.0f}" y="{y:.0f}" width="{s}" height="{s}" rx="{rx}" '
            f'fill="{fill}"{o} style="animation-delay:{delay:.2f}s"/>')

def text(x, y, s, size, fill, delay=0.0, weight="normal", anchor="start"):
    return (f'<text class="fade" x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
            f'font-weight="{weight}" text-anchor="{anchor}" '
            f'style="animation-delay:{delay:.2f}s">{esc(s)}</text>')

def title_bar(parts, t, label, delay=0.0):
    for i in range(3):
        parts.append(sq(36 + i*18, 30, 11, t["reds"][4-i], delay + i*0.08))
    parts.append(text(100, 41, label, 20, t["text"], delay + 0.15, "bold"))

def pixel_word(parts, word, x, y, cell, gap, t, base_delay):
    step = cell + gap
    for li, ch in enumerate(word):
        for r, row in enumerate(GLYPH[ch]):
            for c, bit in enumerate(row):
                px, py = x + li*(5*step+gap*2) + c*step, y + r*step
                if bit == "1":
                    lvl = 4 if (r + c) % 3 else 3
                    parts.append(sq(px, py, cell, t["reds"][lvl],
                                    base_delay + (li*5+c)*0.035 + r*0.02, rx=3))
                else:
                    parts.append(sq(px, py, cell, t["reds"][0],
                                    base_delay + (li*5+c)*0.035, rx=3, opacity=0.55))

PORTRAIT_N = 40  # 40x40 squares (was 28) so facial features survive

def portrait_grid(photo):
    """Return PORTRAIT_N x PORTRAIT_N levels 0-8 from the photo, or None.

    Tight crop on the face (the reference photo has the face centred at
    roughly x=53%, y=37% with a blue backdrop), blue channel ignored so the
    backdrop drops to near-black, then a percentile contrast stretch before
    quantising to 9 red shades - together these keep eyes/hair/jaw readable.
    """
    try:
        from PIL import Image, ImageFilter
    except ImportError:
        return None
    if not photo or not os.path.isfile(photo):
        return None
    try:
        im = Image.open(photo).convert("RGB")
    except Exception:
        return None
    w, h = im.size
    side = int(min(w, h) * 0.66)
    cx, cy = int(w * 0.53), int(h * 0.36)
    x0 = max(0, min(w - side, cx - side // 2))
    y0 = max(0, min(h - side, cy - side // 2))
    im = im.crop((x0, y0, x0 + side, y0 + side))
    im = im.resize((PORTRAIT_N, PORTRAIT_N), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.2, percent=140, threshold=1))
    px = im.load()
    vals, raw = [], []
    for y in range(PORTRAIT_N):
        row = []
        for x in range(PORTRAIT_N):
            r, g, b = px[x, y]
            v = min(r, g)            # subject is B/W (r~g); blue backdrop has low r, so it drops out
            dx, dy = x - (PORTRAIT_N - 1) / 2, y - (PORTRAIT_N - 1) / 2
            inside = dx*dx + dy*dy <= (PORTRAIT_N / 2 - 0.2) ** 2
            row.append(v if inside else None)
            if inside:
                vals.append(v)
        raw.append(row)
    vals.sort()
    lo = vals[int(len(vals) * 0.02)]          # contrast stretch: clip 2% tails
    hi = vals[int(len(vals) * 0.98)]
    span = max(hi - lo, 1)
    grid = []
    for row in raw:
        out = []
        for v in row:
            if v is None:
                out.append(-1)                # outside the circle: draw nothing
            else:
                t = min(1.0, max(0.0, (v - lo) / span)) ** 1.1   # deepen backdrop/hair, face pops
                out.append(min(8, int(t * 9)))
        grid.append(out)
    return grid

def hero(t, grid):
    p = svg_open(900, 360, t)
    rng = random.Random(1598)
    for _ in range(46):  # faint background contribution squares
        p.append(sq(rng.randrange(8, 880), rng.randrange(8, 340), 9,
                    t["reds"][rng.randrange(1, 3)], rng.random()*0.8, opacity=0.35))
    if grid:
        cell, gap, x0, y0 = 6.2, 1.6, 30, 24
        for y, row in enumerate(grid):
            for x, lvl in enumerate(row):
                if lvl >= 0:
                    p.append(sq(x0+x*(cell+gap), y0+y*(cell+gap), cell, t["portrait"][lvl],
                                0.15 + (x+y)*0.012, rx=1.5))
    else:  # fallback: big pixel K
        pixel_word(p, "K", 70, 60, 30, 6, t, 0.15)
    pixel_word(p, "KASIM", 392, 46, 13, 3, t, 0.35)
    pixel_word(p, "PATEL", 392, 172, 13, 3, t, 0.85)
    p.append(text(396, 312, "@kpm1598", 19, t["reds"][4], 1.7, "bold"))
    p.append(text(396, 338, "B.Tech CSE (AI & ML) - DSU, Bengaluru", 16, t["muted"], 1.85))
    p.append("</svg>")
    return "\n".join(p)

def about(t):
    p = svg_open(900, 286, t)
    title_bar(p, t, "$ git log --oneline kasim")
    rows = [
        ("2023", "joined GitHub - Bengaluru, India"),
        ("2026", "LabhSetu with Team Tech Vedas (Aarambh hackathon)"),
        ("2026", "NASA Space Apps - Team BlackCat, BLACKCAT fire intelligence"),
        ("2026", "SkillTrack at AMC HackAttack - workforce planning MVP"),
        ("now ", "DSU student building AI tools & Android apps"),
    ]
    for i, (when, what) in enumerate(rows):
        y = 92 + i*40
        p.append(sq(52, y-13, 13, t["reds"][4-(i % 3)], 0.2+i*0.18, rx=3))
        if i < len(rows)-1:
            p.append(f'<rect x="57" y="{y+2}" width="3" height="26" fill="{t["border"]}"/>')
        p.append(text(84, y, when, 17, t["accent"], 0.3+i*0.18, "bold"))
        p.append(text(150, y, what, 17, t["text"], 0.35+i*0.18))
    p.append("</svg>")
    return "\n".join(p)

def how_i_work(t):
    # Extra sections borrowed from @thesidditavarma's profile reel
    # (Dg8N-clTFfi), Kasim's pick 2026-12-15: "How I work" steps + quote,
    # kept in the red contribution-squares style.
    p = svg_open(900, 340, t)
    title_bar(p, t, "$ cat how-i-work.txt")
    steps = [
        ("01", ["Find a real", "problem"],
         ["Start from a pain", "people actually", "have, not a demo."]),
        ("02", ["Build the MVP", "fast"],
         ["Smallest useful", "version first,", "then grow it."]),
        ("03", ["Test it", "myself"],
         ["Verify it works -", "never trust a", '"done".']),
        ("04", ["Ship, learn,", "improve"],
         ["Release, watch", "real use, fix", "and iterate."]),
    ]
    for i, (num, title, lines) in enumerate(steps):
        x, d = 36 + i*210, 0.2 + i*0.16
        p.append(f'<rect class="fade" x="{x}" y="66" width="198" height="150" rx="12" '
                 f'fill="{t["panel"]}" stroke="{t["border"]}" style="animation-delay:{d:.2f}s"/>')
        for k in range(5):
            p.append(sq(x+14+k*16, 84, 11, t["reds"][min(k, 4)], d+0.1+k*0.05))
        p.append(text(x+14, 128, num, 26, t["accent"], d+0.2, "bold"))
        for li, line in enumerate(title):
            p.append(text(x+62, 116+li*22, line, 16, t["text"], d+0.25+li*0.08, "bold"))
        for li, line in enumerate(lines):
            p.append(text(x+14, 166+li*20, line, 14, t["muted"], d+0.35+li*0.08))
        if i < len(steps)-1:  # arrow squares between cards
            p.append(sq(x+200, 132, 8, t["reds"][3], d+0.45, rx=2))
    # Quote card: Kasim's own portfolio tagline.
    p.append(f'<rect class="fade" x="36" y="232" width="828" height="92" rx="12" '
             f'fill="{t["panel"]}" stroke="{t["border"]}" style="animation-delay:1.0s"/>')
    for k in range(9):  # centred row of red squares above the quote
        p.append(sq(450-64+k*16, 248, 11, t["reds"][4-abs(k-4) % 3], 1.05+k*0.05))
    p.append(text(450, 292, '"Building the Future with Code & AI."', 23,
                  t["text"], 1.2, "bold", anchor="middle"))
    p.append(text(450, 314, "- Kasim Patel", 13, t["muted"], 1.35, anchor="middle"))
    p.append("</svg>")
    return "\n".join(p)

def stack(t):
    p = svg_open(900, 252, t)
    title_bar(p, t, "$ cat stack.txt")
    groups = [("languages", ["Python", "Java", "JavaScript", "Kotlin", "HTML", "CSS"]),
              ("backend  ", ["FastAPI", "Flask", "SQLite"]),
              ("also     ", ["Android", "Apps Script", "Git", "GitHub"])]
    for gi, (label, items) in enumerate(groups):
        y = 96 + gi*56
        p.append(text(36, y+6, label, 16, t["muted"], 0.2+gi*0.25, "bold"))
        x = 150
        for ii, item in enumerate(items):
            w = 34 + len(item)*10
            p.append(f'<rect class="fade" x="{x}" y="{y-20}" width="{w}" height="36" rx="8" '
                     f'fill="{t["panel"]}" stroke="{t["border"]}" '
                     f'style="animation-delay:{0.3+gi*0.25+ii*0.09:.2f}s"/>')
            p.append(sq(x+11, y-6, 11, t["reds"][4-(ii % 3)], 0.35+gi*0.25+ii*0.09))
            p.append(text(x+30, y+6, item, 16, t["text"], 0.4+gi*0.25+ii*0.09))
            x += w + 14
    p.append(text(36, 238, "// from public repos on github.com/kpm1598", 13, t["muted"], 1.4))
    p.append("</svg>")
    return "\n".join(p)

PROJECTS = [
    ("LabhSetu", ["Government schemes you're eligible for -", "a rules engine checks 41 schemes"],
     "FastAPI - SQLite - Team Tech Vedas"),
    ("NASA Space Apps / BLACKCAT", ["Multi-satellite fire intelligence from", "MODIS + VIIRS hot spots"],
     "JavaScript - Team BlackCat"),
    ("Attendance Tracker", ["Per-subject attendance with", "will-I-get-it-back recovery tracking"],
     "Android - JavaScript"),
    ("Smart Warehouse AI", ["Inventory & storage allocation,", "search-based navigation"],
     "FastAPI - SQLite - team project"),
    ("Project Ideas", ["Student project ideas straight into", "Google Sheets via a submission form"],
     "HTML - CSS - JavaScript - Apps Script"),
    ("SkillTrack", ["Workforce planning MVP - skill-gap", "and workload analytics"],
     "Flask - SQLite"),
    ("CleanOS", ["Android storage cleaner - large files &", "duplicates, swipe-to-review deleting"],
     "Kotlin - native Android"),
]

def projects(t):
    p = svg_open(900, 580, t)
    title_bar(p, t, "$ ls ~/projects")
    for i, (name, lines, tech) in enumerate(PROJECTS):
        wide = (i == len(PROJECTS)-1)
        col, row = (0, 3) if wide else (i % 2, i // 2)
        x, y = 36 + col*422, 66 + row*126
        w = 828 if wide else 406
        d = 0.2 + i*0.16
        p.append(f'<rect class="fade" x="{x}" y="{y}" width="{w}" height="112" rx="12" '
                 f'fill="{t["panel"]}" stroke="{t["border"]}" style="animation-delay:{d:.2f}s"/>')
        for k in range(4):
            p.append(sq(x+18+k*17, y+18, 12, t["reds"][4-k], d+0.1+k*0.07))
        p.append(text(x+96, y+30, name, 18, t["text"], d+0.15, "bold"))
        for li, line in enumerate(lines):
            p.append(text(x+18, y+60+li*22, line, 15, t["muted"], d+0.25+li*0.08))
        p.append(text(x+18, y+98, tech, 13, t["reds"][4] if t is THEMES["dark"] else t["reds"][3], d+0.4))
    p.append("</svg>")
    return "\n".join(p)

def stats(t, s):
    p = svg_open(900, 226, t)
    title_bar(p, t, "$ gh stats kpm1598")
    # PR/issue cards removed at Kasim's request (2026-12-15).
    cards = [(s["contributions"], "contributions", "last year"),
             (s["commits"], "commits", "public, authored"),
             (s["public_repos"], "public repos", ""),
             (s["stars"], "stars", "public repos")]
    for i, (num, label, sub) in enumerate(cards):
        x, d = 36 + i*210, 0.2 + i*0.14
        p.append(f'<rect class="fade" x="{x}" y="66" width="198" height="104" rx="12" '
                 f'fill="{t["panel"]}" stroke="{t["border"]}" style="animation-delay:{d:.2f}s"/>')
        for k in range(5):
            p.append(sq(x+14+k*16, 84, 11, t["reds"][min(k, 4)], d+0.1+k*0.05))
        p.append(text(x+14, 138, str(num), 34, t["text"], d+0.2, "bold"))
        p.append(text(x+14, 156, label, 12.5, t["muted"], d+0.3))
        if sub:
            p.append(text(x+14, 170, sub, 10.5, t["muted"], d+0.35))
    p.append(text(36, 204, f'// on GitHub since {s["since"]} - Bengaluru, India - '
                           f'stats generated {s["generated"]}', 13, t["muted"], 1.2))
    p.append("</svg>")
    return "\n".join(p)

LANG_SHADES = ["#f87171", "#dc2626", "#991b1b", "#7f1d1d", "#fca5a5",
               "#b91c1c", "#450a0a"]  # red ramp segments, brightest first

def languages(t, lang_bytes):
    total = sum(lang_bytes.values())
    ranked = sorted(lang_bytes.items(), key=lambda kv: -kv[1])
    top, rest = ranked[:6], sum(v for _, v in ranked[6:])
    if rest:
        top = top + [("Other", rest)]
    p = svg_open(900, 252, t)
    title_bar(p, t, "$ gh languages --public-repos")
    x, bar_w = 36.0, 828.0
    for i, (name, b) in enumerate(top):
        w = bar_w * b / total
        p.append(f'<rect class="fade" x="{x:.1f}" y="76" width="{max(w-3, 2):.1f}" '
                 f'height="30" rx="6" fill="{LANG_SHADES[i % len(LANG_SHADES)]}" '
                 f'style="animation-delay:{0.25+i*0.13:.2f}s"/>')
        x += w
    for i, (name, b) in enumerate(top):
        col, row = i % 4, i // 4
        lx, ly = 36 + col*212, 148 + row*44
        p.append(sq(lx, ly-13, 13, LANG_SHADES[i % len(LANG_SHADES)], 0.6+i*0.1, rx=3))
        p.append(text(lx+24, ly, f"{name} {b/total*100:.1f}%", 16, t["text"],
                      0.65+i*0.1, "bold"))
    p.append(text(36, 236, "// byte-weighted across all public owned repos "
                           "(GitHub languages API)", 13, t["muted"], 1.5))
    p.append("</svg>")
    return "\n".join(p)

def contributions(t, s, contrib):
    start_s, levels = contrib
    start = datetime.date.fromisoformat(start_s)
    offset = (start.weekday() + 1) % 7  # pad back to Sunday
    start -= datetime.timedelta(days=offset)
    levels = "0" * offset + levels
    days = [(start + datetime.timedelta(days=i), int(ch))
            for i, ch in enumerate(levels)]
    active = [d for d, l in days if l > 0]
    longest = cur = 0
    prev = None
    for d, l in days:
        cur = cur + 1 if l > 0 and prev and (d - prev).days == 1 else (1 if l > 0 else 0)
        longest = max(longest, cur)
        prev = d
    current = 0
    for d, l in reversed(days):
        if l > 0:
            current += 1
        elif d == days[-1][0]:
            continue  # today not over yet
        else:
            break
    p = svg_open(900, 330, t)
    title_bar(p, t, "$ gh contributions --last-year")
    cell, gap, x0, y0 = 11, 3.6, 36, 92
    seen_months = set()
    for d, l in days:
        col = (d - start).days // 7
        row = (d.weekday() + 1) % 7
        if d.day <= 7 and (d.year, d.month) not in seen_months:
            seen_months.add((d.year, d.month))
            p.append(text(x0 + col*(cell+gap), 78, d.strftime("%b"), 12,
                          t["muted"], 0.2 + col*0.012))
        p.append(sq(x0 + col*(cell+gap), y0 + row*(cell+gap), cell,
                    t["reds"][l], 0.25 + col*0.014 + row*0.02, rx=2.5))
    ly = y0 + 7*(cell+gap) + 26
    p.append(text(36, ly, "Less", 12, t["muted"], 1.1))
    for k in range(5):
        p.append(sq(78 + k*17, ly-11, 12, t["reds"][k], 1.15 + k*0.06, rx=2.5))
    p.append(text(168, ly, "More", 12, t["muted"], 1.5))
    summary = (f'{s["contributions"]} contributions - {len(active)} active days - '
               f'longest streak {longest} days - current streak {current} days')
    p.append(text(864, ly, summary, 15, t["text"], 1.4, "bold", anchor="end"))
    p.append(text(36, ly+34, f'// real public calendar {days[0][0].isoformat()} to '
                             f'{days[-1][0].isoformat()} - generated {s["generated"]}',
                  13, t["muted"], 1.6))
    p.append("</svg>")
    return "\n".join(p)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--photo", default=os.path.join(HERE, "..", "profile-images",
                                                    "user-profile-reference.jpg"))
    ap.add_argument("--offline", action="store_true",
                    help="use baked verified values, do not fetch live GitHub data")
    args = ap.parse_args()
    os.makedirs(ASSETS, exist_ok=True)
    stats_d, lang_bytes = dict(STATS), dict(LANG_BYTES)
    contrib = (CONTRIB_START, CONTRIB_LEVELS)
    if args.offline:
        print("data: baked values (--offline)")
    else:
        try:
            stats_d, lang_bytes, contrib = fetch_live()
            print("data: live from public GitHub")
        except Exception as e:
            print(f"WARNING: live fetch failed ({e}); using baked "
                  f"{STATS['generated']} values")
    grid = portrait_grid(args.photo)
    print("portrait:", "photo pixels" if grid else "K monogram fallback (no Pillow/photo)")
    builders = {"hero": lambda t: hero(t, grid), "about": about,
                "how-i-work": how_i_work, "stack": stack,
                "stats": lambda t: stats(t, stats_d),
                "languages": lambda t: languages(t, lang_bytes),
                "contributions": lambda t: contributions(t, stats_d, contrib),
                "projects": projects}
    for name, fn in builders.items():
        for theme_name, t in THEMES.items():
            path = os.path.join(ASSETS, f"{name}-{theme_name}.svg")
            with open(path, "w", encoding="utf-8") as f:
                f.write(fn(t))
            print("wrote", os.path.relpath(path, HERE))
    try:  # optional previews, stacked like the README
        import cairosvg
        from PIL import Image
        import io
        for theme_name, bg in (("dark", (13, 17, 23)), ("light", (255, 255, 255))):
            imgs = []
            for name in builders:
                png = cairosvg.svg2png(url=os.path.join(ASSETS, f"{name}-{theme_name}.svg"),
                                       output_width=900)
                imgs.append(Image.open(io.BytesIO(png)).convert("RGB"))
            total = sum(i.height for i in imgs) + 16*(len(imgs)+1)
            canvas = Image.new("RGB", (932, total), bg)
            y = 16
            for im in imgs:
                canvas.paste(im, (16, y)); y += im.height + 16
            out = os.path.join(HERE, "preview.png" if theme_name == "dark" else "preview-light.png")
            canvas.save(out)
            print("wrote", os.path.basename(out))
    except ImportError:
        print("preview skipped (pip install cairosvg pillow to enable)")

if __name__ == "__main__":
    main()

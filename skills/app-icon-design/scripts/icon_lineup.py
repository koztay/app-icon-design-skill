#!/usr/bin/env python3
"""Put candidate icons next to real App Store icons, the way a user will actually meet them.

An icon is never seen alone at 1024 px. It is seen at about 60 pt between other apps. These sheets are the
judgement tool of the skill: look at every one of them, every round.

  python3 icon_lineup.py concept-a.svg concept-b.svg --competitors research/competitors.json --out-dir lineup

  peers.png   each candidate at 200 px between the benchmark icons: is it as resolved as they are?
  shelf.png   App Store search results with the candidates among the direct competitors: would you tap it?
  home.png    Home Screen on a light and a dark wallpaper + the size ladder down to 29 px
  blind-<name>.png   one per candidate: it alone, numbered and unlabelled among famous benchmarks, lesser-known professional icons
                     and a few shelf icons as controls (+ key file),
                     for the blind review

Options: --names "A" "B"   --refs extra.png ...   --only peers shelf home blind explore   --seed 7
         --subtitle "Watch live TV"   (text under the candidate's name on the shelf)

Sheets are built as SVG and rendered with the same renderer as the icons, so no browser is needed.
"""
import argparse
import base64
import json
import os
import random
import sys

sys.dont_write_bytecode = True  # keep the skill folder clean (no __pycache__)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iconlib  # noqa: E402

FONT = "-apple-system, 'SF Pro Text', 'Helvetica Neue', 'Segoe UI', Roboto, Arial, sans-serif"


class Sheet:
    """A tiny SVG page builder: icons are embedded once and placed with the platform mask."""

    def __init__(self, width, bg="#F2F2F4"):
        self.width, self.bg = width, bg
        self.defs, self.body, self.ids = [], [], {}
        self.y = 0

    def icon(self, path, x, y, size, mask=True):
        if path not in self.ids:
            self.ids[path] = f"i{len(self.ids)}"
            with open(path, "rb") as fh:
                data = base64.b64encode(fh.read()).decode("ascii")
            mime = "image/jpeg" if path.lower().endswith((".jpg", ".jpeg")) else "image/png"
            self.defs.append(f'<image id="{self.ids[path]}" width="100" height="100" preserveAspectRatio="none" '
                             f'href="data:{mime};base64,{data}"/>')
        clip = ' clip-path="url(#sq)"' if mask else ""
        self.body.append(f'<g transform="translate({x:.1f} {y:.1f}) scale({size / 100:.4f})">'
                         f'<use href="#{self.ids[path]}"{clip}/></g>')

    def text(self, s, x, y, size=13, fill="#222", weight=400, anchor="start"):
        self.body.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" fill="{fill}" '
                         f'font-weight="{weight}" text-anchor="{anchor}">{iconlib.esc(s)}</text>')

    def rect(self, x, y, w, h, fill, rx=0, extra=""):
        self.body.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" {extra}/>')

    def raw(self, s):
        self.body.append(s)

    def save(self, out_png, height):
        path = iconlib.SQUIRCLE_PATH
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {height}" width="{self.width}" '
               f'height="{height}"><defs><clipPath id="sq"><path d="{path}"/></clipPath>'
               '<linearGradient id="wl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F7C59F"/>'
               '<stop offset=".38" stop-color="#EFA8B8"/><stop offset=".72" stop-color="#A9B6F0"/>'
               '<stop offset="1" stop-color="#7FD0E8"/></linearGradient>'
               '<linearGradient id="wd" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0B1020"/>'
               '<stop offset=".45" stop-color="#1B2440"/><stop offset="1" stop-color="#3A2350"/></linearGradient>'
               + "".join(self.defs) + f'</defs><rect width="{self.width}" height="{height}" fill="{self.bg}"/>'
               + "".join(self.body) + "</svg>")
        svg_path = os.path.splitext(out_png)[0] + ".svg"
        with open(svg_path, "w", encoding="utf-8") as fh:
            fh.write(svg)
        try:
            iconlib.render_svg(svg_path, out_png, self.width, height)
            os.remove(svg_path)
            return out_png
        except Exception as exc:
            iconlib.warn(f"could not render the sheet ({exc}); open {svg_path} in a browser instead")
            return svg_path


def load_competitors(path):
    if not path:
        return []
    base = os.path.dirname(os.path.abspath(path))
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    apps = []
    for a in data.get("apps", []):
        a = dict(a)
        a["path"] = os.path.join(base, a["icon"])
        if os.path.exists(a["path"]):
            apps.append(a)
    return apps


def ratings(n):
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}K" if n >= 1e3 else str(n)


def header(sheet, title, note):
    sheet.text(title, 40, 52, 22, "#111", 700)
    sheet.text(note, 40, 78, 14, "#555")
    return 100


def cut(s, n):
    s = str(s)
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


# ----------------------------------------------------------------------------- sheets

def contact_sheet(apps, base_dir, out_png):
    """Research sheet: every fetched icon, grouped, with names. Used by fetch_store_icons.py."""
    cols, cell, size = 10, 152, 128
    sheet = Sheet(40 * 2 + cols * cell)
    y = header(sheet, "Category research",
               "Benchmarks set the quality bar. Direct competitors are the shelf. Read each group for ground colour, "
               "glyph subject, glyph size and depth.")
    for group, title in (("own", "The app today"), ("benchmark", "Benchmarks: the quality bar"),
                         ("direct", "Direct competitors: the shelf"), ("chart", "Category top chart")):
        items = [a for a in apps if a["group"] == group]
        if not items:
            continue
        y += 34
        sheet.text(f"{title.upper()} ({len(items)})", 40, y, 13, "#666", 600)
        y += 16
        for i, a in enumerate(items):
            x = 40 + (i % cols) * cell
            yy = y + (i // cols) * 196
            path = a.get("path") or os.path.join(base_dir, a["icon"])
            sheet.icon(path, x, yy, size)
            sheet.text(cut(a["name"], 21), x, yy + size + 18, 12, "#222")
            sheet.text(f"{ratings(a['ratings'])} ratings", x, yy + size + 34, 11, "#888")
        y += ((len(items) + cols - 1) // cols) * 196
    return sheet.save(out_png, y + 30)


def peers_sheet(cands, apps, out_png):
    bench = [a for a in apps if a["group"] == "benchmark"] or sorted(apps, key=lambda a: -a["ratings"])
    bench = bench[:6]
    size, gap = 200, 28
    sheet = Sheet(80 + (len(bench) + 1) * (size + gap))
    y = header(sheet, "Peer test",
               "Each candidate between the category's best icons at the same size. Judge craft: is it as bold, as "
               "clean and as deliberately lit as its neighbours?")
    half = len(bench) // 2
    for c in cands:
        y += 30
        sheet.text(c["name"].upper(), 40, y, 13, "#666", 600)
        y += 16
        row = [(a, False) for a in bench[:half]] + [(c, True)] + [(a, False) for a in bench[half:]]
        for i, (a, mine) in enumerate(row):
            x = 40 + i * (size + gap)
            sheet.icon(a["path"], x, y, size)
            sheet.text(cut(a["name"], 28), x + size / 2, y + size + 22, 12, "#0A58D0" if mine else "#888",
                       700 if mine else 400, "middle")
        y += size + 44
    return sheet.save(out_png, y + 24)


def shelf_sheet(cands, apps, out_png, subtitle):
    direct = [a for a in apps if a["group"] == "direct"] or [a for a in apps if a["group"] != "own"]
    direct = direct[:max(4, 12 - len(cands))]
    items = [("ref", a) for a in direct]
    for i, c in enumerate(cands):  # realistic positions: not first, spread out
        items.insert(min(len(items), 2 + i * 3), ("me", c))
    width, colw, rowh = 1280, 552, 122
    sheet = Sheet(width)
    y = header(sheet, "Shelf test: App Store search results",
               "Candidates among the direct competitors. Where does the eye land first? Which looks most trustworthy? "
               "Does a candidate vanish or resemble another app?")
    rows = (len(items) + 1) // 2
    sheet.rect(40, y + 10, width - 80, rows * rowh + 12, "#FFFFFF", 18)
    for i, (kind, a) in enumerate(items):
        x = 66 + (i % 2) * (colw + 28)
        yy = y + 26 + (i // 2) * rowh
        sheet.icon(a["path"], x, yy, 92)
        mine = kind == "me"
        sheet.text(cut(a["name"], 32), x + 110, yy + 30, 17, "#0A58D0" if mine else "#111", 600)
        sheet.text(cut(subtitle if mine else (a.get("genre") or ""), 44), x + 110, yy + 52, 13, "#8A8A8E")
        if mine:
            sheet.text("candidate", x + 110, yy + 74, 12, "#0A58D0", 600)
        else:
            stars = "★" * int(round(a.get("rating") or 0))
            sheet.text(f"{stars} {ratings(a['ratings'])}", x + 110, yy + 74, 12, "#8A8A8E")
        sheet.rect(x + colw - 96, yy + 30, 76, 32, "#EEEEF0", 16)
        sheet.text("GET", x + colw - 58, yy + 51, 15, "#0A7AFF", 700, "middle")
        if i // 2 < rows - 1:
            sheet.rect(x + 110, yy + rowh - 14, colw - 130, 1, "#E6E6EA")
    return sheet.save(out_png, y + rows * rowh + 60)


def home_sheet(cands, apps, out_png, seed):
    rng = random.Random(seed)
    others = [a for a in apps if a["group"] in ("benchmark", "direct", "chart")]
    rng.shuffle(others)
    others = others[:max(0, 20 - len(cands))]
    tiles = [("ref", a) for a in others]
    for i, c in enumerate(cands):
        tiles.insert(min(len(tiles), 5 + i * 4), ("me", c))
    # drawn at 2x: a 60 pt icon is 120 px, as on a real @2x display
    icon, step_x, step_y, pw = 120, 176, 196, 780
    rows = (len(tiles) + 3) // 4
    ph = 90 + rows * step_y + 20
    sheet = Sheet(40 * 2 + pw * 2 + 40)
    y = header(sheet, "Home Screen (60 pt icons shown at 2x)",
               "Find the candidates without reading labels. If you must search, the icon is too quiet. If the idea "
               "does not read here, it does not read.")
    for p, wall in enumerate(("wl", "wd")):
        px = 40 + p * (pw + 40)
        sheet.rect(px, y + 14, pw, ph, f"url(#{wall})", 64)
        for i, (kind, a) in enumerate(tiles):
            x = px + 62 + (i % 4) * step_x
            yy = y + 74 + (i // 4) * step_y
            sheet.icon(a["path"], x, yy, icon)
            label = a["name"].split(":")[0].split(" - ")[0]
            sheet.text(cut(label, 12), x + icon / 2, yy + icon + 30, 22, "#FFFFFF", 500, "middle")
    y += ph + 60
    sheet.text("SIZE LADDER: 180 · 120 · 87 · 60 · 40 · 29 PX (TRUE PIXELS)", 40, y, 13, "#666", 600)
    y += 20
    for c in cands:
        x = 40
        for s in (180, 120, 87, 60, 40, 29):
            sheet.icon(c["path"], x, y + 180 - s, s)
            x += s + 26
        sheet.text(c["name"], x + 10, y + 172, 15, "#111", 600)
        y += 214
    return sheet.save(out_png, y + 10)


def blind_sheet(cands, apps, out_png, seed, count=12):
    rng = random.Random(seed)
    # A sheet of famous brands plus one unknown icon always ranks the unknown one last (a real, well-made but
    # lesser-known icon does too). So the sheet carries two kinds of control and the candidate is read against
    # them, not against an absolute place: "pro" controls are the least-famous benchmarks, "shelf" controls are
    # ordinary direct competitors.
    refs = sorted((a for a in apps if a["group"] == "benchmark"), key=lambda a: -(a.get("ratings") or 0))
    rest = [a for a in apps if a["group"] in ("direct", "chart")]
    rng.shuffle(rest)
    room = max(0, count - len(cands))
    n_shelf = min(len(rest), 3 if room >= 9 else 2 if room >= 6 else 0)
    n_pro = min(max(0, len(refs) - 3), 4 if room >= 10 else 3)
    pros = refs[len(refs) - n_pro:] if n_pro else []
    famous = refs[:len(refs) - n_pro][:max(0, room - n_shelf - n_pro)]
    pool = ([("candidate", c) for c in cands] + [("famous", a) for a in famous] +
            [("pro-control", a) for a in pros] + [("shelf-control", a) for a in rest[:n_shelf]])
    rng.shuffle(pool)
    cols = 4 if len(pool) <= 12 else 5
    size, step = 200, 232
    sheet = Sheet(80 + cols * step - (step - size))
    y = header(sheet, "App icons, one category", "Unlabelled on purpose.")
    key = []
    for i, (kind, a) in enumerate(pool):
        x = 40 + (i % cols) * step
        yy = y + 16 + (i // cols) * (size + 58)
        sheet.icon(a["path"], x, yy, size)
        sheet.text(str(i + 1), x + size / 2, yy + size + 28, 17, "#111", 700, "middle")
        key.append({"number": i + 1, "kind": kind, "name": a["name"]})
    rows = (len(pool) + cols - 1) // cols
    out = sheet.save(out_png, y + rows * (size + 58) + 30)
    with open(os.path.splitext(out_png)[0] + "-key.json", "w", encoding="utf-8") as fh:
        json.dump(key, fh, indent=1, ensure_ascii=False)
    return out


def explore_sheet(cands, apps, out_png):
    """Many numbered candidates at Home Screen-ish size under one row of benchmarks, for picking by eye."""
    cols, size, step = 8, 132, 156
    sheet = Sheet(80 + cols * step - (step - size))
    y = header(sheet, "Exploration", "Pick by eye. The top row is the level to reach; everything below is a draft.")
    refs = sorted((a for a in apps if a["group"] == "benchmark"), key=lambda a: -(a.get("ratings") or 0))[:cols]
    if refs:
        y += 30
        sheet.text("BENCHMARKS", 40, y, 13, "#666", 600)
        y += 14
        for i, a in enumerate(refs):
            sheet.icon(a["path"], 40 + i * step, y, size)
        y += size + 30
    y += 16
    sheet.text(f"CANDIDATES ({len(cands)})", 40, y, 13, "#666", 600)
    y += 14
    for i, c in enumerate(cands):
        x, yy = 40 + (i % cols) * step, y + (i // cols) * (size + 44)
        sheet.icon(c["path"], x, yy, size)
        sheet.text(f"{i + 1}  {cut(c['name'], 14)}", x + size / 2, yy + size + 20, 12, "#222", 600, "middle")
    rows = (len(cands) + cols - 1) // cols
    return sheet.save(out_png, y + rows * (size + 44) + 20)


# ----------------------------------------------------------------------------- cli

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("candidates", nargs="+", help="candidate icons (.svg or .png), full-bleed squares")
    ap.add_argument("--names", nargs="*", default=[], help="display names for the candidates")
    ap.add_argument("--competitors", help="competitors.json written by fetch_store_icons.py")
    ap.add_argument("--refs", nargs="*", default=[], help="extra reference icon files (treated as benchmarks)")
    ap.add_argument("--only", nargs="*", default=[], choices=["peers", "shelf", "home", "blind", "explore"])
    ap.add_argument("--subtitle", default="Your app subtitle", help="subtitle under candidates on the shelf")
    ap.add_argument("--seed", type=int, default=7, help="shuffle seed for home and blind sheets")
    ap.add_argument("--out-dir", default="lineup")
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    renders = os.path.join(args.out_dir, "renders")
    apps = load_competitors(args.competitors)
    for ref in args.refs:
        apps.append({"name": os.path.splitext(os.path.basename(ref))[0], "group": "benchmark", "ratings": 0,
                     "rating": 0, "genre": "", "path": iconlib.to_png(ref, renders)})
    if not apps:
        iconlib.warn("no competitor icons given: the sheets will show the candidates alone, which proves little. "
                     "Run fetch_store_icons.py first or pass --refs.")
    cands = []
    for i, path in enumerate(args.candidates):
        name = args.names[i] if i < len(args.names) else os.path.splitext(os.path.basename(path))[0]
        cands.append({"name": name, "path": iconlib.to_png(path, renders, 512), "ratings": 0, "group": "candidate"})

    want = args.only or ["peers", "shelf", "home", "blind"]
    made = []
    if "peers" in want:
        made.append(peers_sheet(cands, apps, os.path.join(args.out_dir, "peers.png")))
    if "shelf" in want:
        made.append(shelf_sheet(cands, apps, os.path.join(args.out_dir, "shelf.png"), args.subtitle))
    if "home" in want:
        made.append(home_sheet(cands, apps, os.path.join(args.out_dir, "home.png"), args.seed))
    if "explore" in want:
        made.append(explore_sheet(cands, apps, os.path.join(args.out_dir, "explore.png")))
    if "blind" in want:
        # one sheet per candidate: several drafts on one sheet give themselves away as drafts
        for i, c in enumerate(cands):
            name = "blind.png" if len(cands) == 1 else f"blind-{iconlib.slugify(c['name'])}.png"
            made.append(blind_sheet([c], apps, os.path.join(args.out_dir, name), args.seed + i))
    for m in made:
        print(m)
    print("Open every sheet and look at it before deciding anything.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

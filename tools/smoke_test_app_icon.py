#!/usr/bin/env python3
"""Smoke-test the app-icon-design scripts end to end, offline (used by CI on Windows, macOS and Linux).

  python tools/smoke_test_app_icon.py

The App Store fetch is not exercised (no network in CI); a fake research folder stands in for it.
PNG-dependent checks run only when a faithful SVG renderer (rsvg-convert, Chromium, Inkscape) is available.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "app-icon-design")
SCRIPTS = os.path.join(SKILL, "scripts")
sys.dont_write_bytecode = True
sys.path.insert(0, SCRIPTS)

ICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024"><title>Test icon</title>
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#24262C"/>
<stop offset="1" stop-color="#0A0B0D"/></linearGradient>
<filter id="s" x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx="0" dy="20" stdDeviation="20"
flood-color="#000" flood-opacity=".5"/></filter></defs>
<g id="background"><rect width="1024" height="1024" fill="url(#g)"/></g>
<g id="foreground"><path d="M340 250 L760 512 L340 774 Z" fill="#F5B83D" filter="url(#s)"/></g></svg>
"""
BAD = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">
<rect width="1024" height="1024" fill="#8C7B62"/>
<g fill="none" stroke="#3A2E1C" stroke-opacity="0.25" stroke-width="6"><circle cx="512" cy="512" r="300"/></g>
<text x="400" y="560" font-size="200">M</text></svg>
"""
REF = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024"><rect width="1024" height="1024" fill="{bg}"/>
<circle cx="512" cy="512" r="300" fill="{fg}"/></svg>
"""

failures = []


def run(name, args, expect=(), code=0):
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    p = subprocess.run([sys.executable] + args, cwd=SKILL, env=env, capture_output=True)
    out = (p.stdout + p.stderr).decode("utf-8", "replace")
    problems = []
    if p.returncode != code:
        problems.append(f"exit code {p.returncode} (wanted {code})")
    if "Traceback (most recent call last)" in out:
        problems.append("traceback")
    for e in expect:
        if os.path.isabs(e):
            if not os.path.exists(e):
                problems.append(f"missing file {e}")
        elif e not in out:
            problems.append(f"output lacks {e!r}")
    print(f"[{'ok  ' if not problems else 'FAIL'}] {name}")
    if problems:
        failures.append(name)
        print("       " + "; ".join(problems))
        print("       " + out.strip().replace("\n", "\n       ")[-2500:])
    return out


def check(name, ok):
    print(f"[{'ok  ' if ok else 'FAIL'}] {name}")
    if not ok:
        failures.append(name)


def fake_project(root):
    cat = os.path.join(root, "App", "Assets.xcassets")
    os.makedirs(os.path.join(cat, "AppIcon.appiconset"))
    os.makedirs(os.path.join(cat, "AccentColor.colorset"))
    with open(os.path.join(cat, "AccentColor.colorset", "Contents.json"), "w") as fh:
        json.dump({"colors": [{"color": {"components": {"red": "0xE0", "green": "0xB6", "blue": "0x66"}}}]}, fh)
    os.makedirs(os.path.join(root, "App.xcodeproj"))
    with open(os.path.join(root, "App.xcodeproj", "project.pbxproj"), "w") as fh:
        fh.write('PRODUCT_BUNDLE_IDENTIFIER = com.example.smoke;\nSDKROOT = iphoneos;\n'
                 'INFOPLIST_KEY_CFBundleDisplayName = "Smoke Player";\n')
    with open(os.path.join(root, "App", "Theme.swift"), "w") as fh:
        fh.write('let gold = Color(hex: "#E0B666")\nlet ink = Color(hex: "#141311")\n')
    meta = os.path.join(root, "fastlane", "metadata", "en-US")
    os.makedirs(meta)
    with open(os.path.join(meta, "subtitle.txt"), "w") as fh:
        fh.write("Live TV and movies")
    return cat


def main():
    import iconlib
    tmp = tempfile.mkdtemp(prefix="icon-smoke-")
    try:
        S = lambda f: os.path.join(SCRIPTS, f)
        text = open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8").read()
        m = re.match(r"---\nname: (.+)\ndescription: (.+?)\n---\n", text, re.S)
        check("SKILL.md frontmatter", bool(m) and m.group(1).strip() == "app-icon-design"
              and len(m.group(2)) <= 1024)
        for ref in sorted(set(re.findall(r"`((?:references|templates|scripts)/[\w.-]+)`", text))):
            check(f"SKILL.md mentions existing file {ref}", os.path.exists(os.path.join(SKILL, ref)))

        # pure-Python PNG round trip and analysis
        px = [[(245, 184, 61, 255) if 20 <= x < 44 and 16 <= y < 48 else (12, 12, 14, 255) for x in range(64)]
              for y in range(64)]
        png = os.path.join(tmp, "rt.png")
        iconlib.write_png(png, 64, 64, px, alpha=False)
        w, h, back = iconlib.read_png(png)
        look = iconlib.analyze(back)
        check("PNG round trip + analysis", (w, h) == (64, 64) and back[30][30][:3] == (245, 184, 61)
              and look["ground_family"] == "black" and 0.3 < look["glyph_width"] < 0.45 and look["contrast"] > 5)

        icon, bad = os.path.join(tmp, "icon.svg"), os.path.join(tmp, "bad.svg")
        for path, body in ((icon, ICON), (bad, BAD)):
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(body)

        proj = os.path.join(tmp, "proj")
        cat = fake_project(proj)
        iconlib.write_png(os.path.join(cat, "AppIcon.appiconset", "icon.png"), 64, 64, px, alpha=False)
        out = os.path.join(tmp, "work")
        run("app_scan", [S("app_scan.py"), proj, "--out", out],
            ["Smoke Player", "com.example.smoke", "iOS", "#E0B666", "Live TV and movies",
             os.path.join(out, "app-profile.md"), os.path.join(out, "current-icon.png")])
        run("fetch_store_icons needs an argument", [S("fetch_store_icons.py")], ["give at least one"], code=2)

        faithful = [b for b in iconlib.render_backends() if b in iconlib.FAITHFUL]
        if not faithful:
            print("[skip] render-dependent checks (no rsvg-convert / Chromium / Inkscape on this machine)")
        else:
            # fake research set
            research = os.path.join(tmp, "research")
            os.makedirs(os.path.join(research, "icons"))
            apps = []
            for i, (bg, fg, group) in enumerate((("#0A0A0A", "#E50914", "benchmark"), ("#1557E0", "#FFFFFF", "benchmark"),
                                                 ("#3B2FBF", "#FFFFFF", "direct"), ("#2A5BD7", "#DDE6FF", "direct"),
                                                 ("#4433CC", "#FFFFFF", "direct"), ("#1E66F5", "#FFFFFF", "direct"),
                                                 ("#2244DD", "#EEEEFF", "direct"), ("#5522CC", "#FFFFFF", "direct"))):
                svg = os.path.join(tmp, f"ref{i}.svg")
                with open(svg, "w") as fh:
                    fh.write(REF.format(bg=bg, fg=fg))
                p = os.path.join(research, "icons", f"{group}-{i}.png")
                iconlib.render_svg(svg, p, 256)
                k = iconlib.analyze(iconlib.flatten(iconlib.load_small(p, 96)))
                apps.append({"id": i, "name": f"Ref {i}", "group": group, "ratings": 1000 * i, "rating": 4.5,
                             "genre": "Entertainment", "icon": os.path.relpath(p, research), "look": k})
            comp = os.path.join(research, "competitors.json")
            with open(comp, "w") as fh:
                json.dump({"apps": apps}, fh)

            run("icon_audit (clean icon)", [S("icon_audit.py"), icon, "--competitors", comp], ["0 fail", "black"])
            run("icon_audit (bad icon fails)", [S("icon_audit.py"), bad], ["live <text>", "low-opacity", "muddy"],
                code=1)
            lineup = os.path.join(tmp, "lineup")
            run("icon_lineup", [S("icon_lineup.py"), icon, "--names", "Test", "--competitors", comp,
                                "--out-dir", lineup],
                [os.path.join(lineup, f) for f in ("peers.png", "shelf.png", "home.png", "blind.png",
                                                    "blind-key.json")])
            exp = os.path.join(tmp, "export")
            run("export_app_icons", [S("export_app_icons.py"), icon, "--platforms", "ios", "macos", "tvos",
                                     "android", "web", "layers", "--out", exp],
                [os.path.join(exp, "icon-1024.png"),
                 os.path.join(exp, "ios", "AppIcon.appiconset", "Contents.json"),
                 os.path.join(exp, "tvos", "App Icon.imagestack", "Front.imagestacklayer", "Content.imageset",
                              "front@2x.png"),
                 os.path.join(exp, "android", "res", "mipmap-anydpi-v26", "ic_launcher.xml"),
                 os.path.join(exp, "macos", "AppIcon-macOS.appiconset", "icon_16x16.png"),
                 os.path.join(exp, "web", "apple-touch-icon.png"), os.path.join(exp, "layers", "foreground.svg")])
            if os.path.exists(os.path.join(exp, "icon-1024.png")):
                with open(os.path.join(exp, "icon-1024.png"), "rb") as fh:
                    head = fh.read(26)
                check("App Store icon is 1024 px opaque RGB", head[16:24] == b"\x00\x00\x04\x00\x00\x00\x04\x00"
                      and head[25] == 2)

        caches = [d for d, _, _ in os.walk(SKILL) if os.path.basename(d) == "__pycache__"]
        check("no __pycache__ written into the skill folder", not caches)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print()
    if failures:
        print(f"{len(failures)} check(s) failed: {', '.join(failures)}")
        sys.exit(1)
    print("all checks passed")


if __name__ == "__main__":
    main()

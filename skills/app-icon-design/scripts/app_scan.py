#!/usr/bin/env python3
"""Scan an app's project folder and collect everything an icon designer should know before drawing.

  python3 app_scan.py /path/to/project --out icon-work
  python3 app_scan.py /path/to/project --out icon-work --lookup     # also read the public App Store listing

Finds, without running or changing anything in the project:
  - platforms and targets (iOS, tvOS, macOS, watchOS, visionOS, Android, Flutter, React Native / Expo, web)
  - app name, bundle / application id, store category
  - the current icon (copied to <out>/current-icon.png and measured), layered tvOS and Android icons
  - brand colours: asset-catalog colour sets, Android colors.xml, theme/colour source files (ranked by use)
  - fonts shipped with the app
  - store listing text (fastlane metadata, listing files) and README summary
  - screenshots and design references worth looking at

Writes <out>/app-profile.md (read this) and <out>/app-profile.json.

--lookup sends only the bundle id to Apple's public lookup API to fetch the store name, category, description
and icon. Leave it off for unreleased or confidential apps.
"""
import argparse
import json
import os
import plistlib
import re
import shutil
import sys
import urllib.parse
import urllib.request

sys.dont_write_bytecode = True  # keep the skill folder clean (no __pycache__)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iconlib  # noqa: E402

SKIP = {".git", "node_modules", "Pods", "build", "Build", "DerivedData", ".build", "dist", ".gradle", ".idea",
        "vendor", "Carthage", ".dart_tool", ".next", "__pycache__", ".venv", "venv", "graphify-out", ".swiftpm",
        "xcuserdata", ".expo", "target", "out", "coverage", "tmp"}
IMG = (".png", ".jpg", ".jpeg", ".webp")
HEX = re.compile(r"(?:#|0x(?:FF|ff)?)([0-9A-Fa-f]{6})\b")
MAX_FILES = 60000


def walk(root):
    count = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP and not d.endswith(".xcarchive"))
        count += len(filenames)
        if count > MAX_FILES:
            iconlib.warn(f"stopped after {MAX_FILES} files; point the scan at the app folder instead of the repo root")
            return
        yield dirpath, dirnames, filenames


def read(path, limit=400000):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read(limit)
    except OSError:
        return ""


def rel(path, root):
    return os.path.relpath(path, root)


def colour_from_components(comp):
    def conv(v):
        v = str(v)
        if v.lower().startswith("0x"):
            return int(v, 16)
        f = float(v)
        return round(f * 255) if f <= 1.0 else round(f)
    try:
        return "#%02X%02X%02X" % (conv(comp["red"]), conv(comp["green"]), conv(comp["blue"]))
    except (KeyError, ValueError):
        return None


def scan(root):
    p = {"root": os.path.abspath(root), "platforms": [], "names": [], "ids": [], "categories": [], "icons": [],
         "layered_icons": [], "colorsets": [], "colour_files": {}, "fonts": [], "listing": {}, "screenshots": [],
         "design_refs": [], "readme": "", "notes": []}
    plat, hexes = set(), {}
    shots = []
    for dirpath, dirnames, filenames in walk(root):
        base = os.path.basename(dirpath)
        low = dirpath.lower()
        # ---- Apple asset catalogs
        if base.endswith(".appiconset"):
            best = None
            for fn in filenames:
                if fn.lower().endswith(IMG):
                    full = os.path.join(dirpath, fn)
                    size = os.path.getsize(full)
                    if best is None or size > best[0]:
                        best = (size, full)
            if best:
                p["icons"].append({"kind": "appiconset", "path": best[1], "set": rel(dirpath, root)})
        if base.endswith((".brandassets", ".imagestack", ".solidimagestack")) and base.endswith(".brandassets"):
            p["layered_icons"].append({"kind": "tvOS brand assets", "path": rel(dirpath, root)})
            plat.add("tvOS")
        if base.endswith(".icon"):
            p["layered_icons"].append({"kind": "Icon Composer (.icon)", "path": rel(dirpath, root)})
        if base.endswith(".colorset") and "Contents.json" in filenames:
            try:
                data = json.loads(read(os.path.join(dirpath, "Contents.json")))
                for c in data.get("colors", []):
                    hx = colour_from_components(c.get("color", {}).get("components", {}))
                    if hx:
                        dark = any(a.get("value") == "dark" for a in c.get("appearances", []))
                        p["colorsets"].append({"name": base[:-9], "hex": hx, "dark": dark})
            except (ValueError, AttributeError):
                pass
        if base.endswith(".xcodeproj") and "project.pbxproj" in filenames:
            pbx = read(os.path.join(dirpath, "project.pbxproj"), 3000000)
            for key, bucket in (("PRODUCT_BUNDLE_IDENTIFIER", "ids"), ("INFOPLIST_KEY_CFBundleDisplayName", "names"),
                                ("PRODUCT_NAME", "names"), ("INFOPLIST_KEY_LSApplicationCategoryType", "categories")):
                for m in re.finditer(key + r"\s*=\s*\"?([^\";\n]+)\"?;", pbx):
                    v = m.group(1).strip()
                    if "$(" not in v and v not in p[bucket]:
                        p[bucket].append(v)
            for sdk, name in (("iphoneos", "iOS"), ("appletvos", "tvOS"), ("macosx", "macOS"),
                              ("watchos", "watchOS"), ("xros", "visionOS")):
                if re.search(r"SDKROOT\s*=\s*" + sdk, pbx) or f"SUPPORTED_PLATFORMS = \"{sdk}" in pbx:
                    plat.add(name)
            if "TARGETED_DEVICE_FAMILY" in pbx and "iOS" not in plat and "appletvos" not in pbx:
                plat.add("iOS")
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            lfn = fn.lower()
            # ---- plists
            if fn == "Info.plist" and "/pods/" not in low:
                try:
                    with open(full, "rb") as fh:
                        info = plistlib.load(fh)
                    for key in ("CFBundleDisplayName", "CFBundleName"):
                        v = info.get(key)
                        if isinstance(v, str) and "$(" not in v and v not in p["names"]:
                            p["names"].append(v)
                    v = info.get("LSApplicationCategoryType")
                    if isinstance(v, str) and v and v not in p["categories"]:
                        p["categories"].append(v)
                except Exception:
                    pass
            # ---- Android
            elif fn == "AndroidManifest.xml":
                plat.add("Android")
                m = re.search(r'package="([^"]+)"', read(full))
                if m and m.group(1) not in p["ids"]:
                    p["ids"].append(m.group(1))
            elif lfn in ("build.gradle", "build.gradle.kts"):
                m = re.search(r'applicationId\s*=?\s*"([^"]+)"', read(full))
                if m:
                    plat.add("Android")
                    if m.group(1) not in p["ids"]:
                        p["ids"].append(m.group(1))
            elif fn == "colors.xml" and "/res/values" in low.replace(os.sep, "/"):
                for m in re.finditer(r'<color name="([^"]+)">\s*#([0-9A-Fa-f]{6,8})\s*</color>', read(full)):
                    p["colorsets"].append({"name": m.group(1), "hex": "#" + m.group(2)[-6:].upper(),
                                           "dark": "night" in low})
            elif fn == "strings.xml" and low.replace(os.sep, "/").endswith("/res/values"):
                m = re.search(r'<string name="app_name">([^<]+)</string>', read(full))
                if m and m.group(1) not in p["names"]:
                    p["names"].append(m.group(1))
            elif lfn.startswith("ic_launcher") and lfn.endswith(IMG + (".xml",)) and "xxxhdpi" in low + "anydpi":
                if lfn.endswith(IMG):
                    p["icons"].append({"kind": "android launcher", "path": full, "set": rel(dirpath, root)})
                elif "anydpi" in low:
                    p["layered_icons"].append({"kind": "Android adaptive icon", "path": rel(full, root)})
            # ---- cross-platform
            elif fn == "pubspec.yaml":
                plat.add("Flutter")
                txt = read(full)
                for key, bucket in (("name", "names"), ("description", None)):
                    m = re.search(r"^" + key + r":\s*(.+)$", txt, re.M)
                    if m and bucket and m.group(1).strip() not in p["names"]:
                        p["names"].append(m.group(1).strip())
                    elif m and not bucket:
                        p["listing"].setdefault("description", m.group(1).strip().strip("'\""))
            elif fn in ("app.json", "app.config.json"):
                try:
                    cfg = json.loads(read(full))
                    expo = cfg.get("expo", cfg)
                    if isinstance(expo, dict) and ("icon" in expo or "slug" in expo):
                        plat.add("Expo / React Native")
                        if expo.get("name") and expo["name"] not in p["names"]:
                            p["names"].append(expo["name"])
                        if expo.get("icon"):
                            ipath = os.path.normpath(os.path.join(dirpath, expo["icon"]))
                            if os.path.exists(ipath):
                                p["icons"].append({"kind": "expo icon", "path": ipath, "set": rel(dirpath, root)})
                except ValueError:
                    pass
            elif fn in ("manifest.json", "manifest.webmanifest", "site.webmanifest"):
                try:
                    cfg = json.loads(read(full))
                    if isinstance(cfg, dict) and "icons" in cfg:
                        plat.add("Web / PWA")
                        if cfg.get("name") and cfg["name"] not in p["names"]:
                            p["names"].append(cfg["name"])
                        for key in ("theme_color", "background_color"):
                            if cfg.get(key):
                                p["colorsets"].append({"name": key, "hex": str(cfg[key]).upper(), "dark": False})
                except ValueError:
                    pass
            # ---- listing text
            elif "/metadata/" in low.replace(os.sep, "/") + "/" and lfn in (
                    "name.txt", "subtitle.txt", "description.txt", "keywords.txt", "promotional_text.txt",
                    "title.txt", "short_description.txt", "full_description.txt"):
                if "en" in low.rsplit(os.sep, 1)[-1].lower() or lfn[:-4] not in p["listing"]:
                    p["listing"][lfn[:-4]] = read(full, 4000).strip()
            elif re.match(r"(listing|store|app-?store|metadata).*\.(md|txt)$", lfn) and "description" not in p["listing"]:
                p["listing"]["listing_file"] = rel(full, root)
                p["listing"]["listing_excerpt"] = read(full, 1800).strip()
            elif lfn in ("readme.md", "readme") and not p["readme"] and dirpath.count(os.sep) - root.count(os.sep) <= 1:
                p["readme"] = read(full, 1500).strip()
            # ---- fonts, screenshots, design references
            elif lfn.endswith((".ttf", ".otf")):
                name = re.sub(r"[-_](regular|bold|medium|semibold|light|italic|black|thin|extrabold|variable.*)$", "",
                              os.path.splitext(fn)[0], flags=re.I)
                if name not in p["fonts"]:
                    p["fonts"].append(name)
            elif lfn.endswith(IMG) and re.search(r"screenshot|screen-shot|store|preview|marketing", low + "/" + lfn):
                if ".appiconset" not in low and ".imageset" not in low:
                    shots.append((os.path.getsize(full), full))
            elif lfn.endswith((".fig", ".sketch", ".psd", ".ai", ".icon")) or (
                    lfn.endswith((".svg", ".pdf")) and re.search(r"logo|brand|icon", lfn)):
                p["design_refs"].append(rel(full, root))
            # ---- colour tokens in source
            if lfn.endswith((".swift", ".kt", ".dart", ".ts", ".tsx", ".js", ".css", ".scss", ".xml", ".json")) and \
                    re.search(r"colou?r|theme|palette|token|style|brand|design", lfn):
                txt = read(full, 200000)
                found = HEX.findall(txt)
                if found:
                    p["colour_files"][rel(full, root)] = len(found)
                    for hx in found:
                        hx = "#" + hx.upper()
                        hexes[hx] = hexes.get(hx, 0) + 1
    p["platforms"] = sorted(plat)
    shots.sort(reverse=True)
    p["screenshots"] = [s[1] for s in shots[:12]]
    ranked = sorted(hexes.items(), key=lambda kv: -kv[1])
    p["source_colours"] = [{"hex": hx, "uses": n, "family": iconlib.hue_name(_rgb(hx))} for hx, n in ranked[:16]]
    p["colour_files"] = dict(sorted(p["colour_files"].items(), key=lambda kv: -kv[1])[:8])
    return p


def _rgb(hx):
    return tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5))


def store_lookup(bundle_id, country):
    q = urllib.parse.urlencode({"bundleId": bundle_id, "country": country})
    req = urllib.request.Request(f"https://itunes.apple.com/lookup?{q}", headers={"User-Agent": "app-icon-design-skill"})
    with urllib.request.urlopen(req, timeout=30) as fh:
        results = json.loads(fh.read().decode("utf-8")).get("results", [])
    return results[0] if results else None


def measure_icon(path, out_dir, name):
    dst = os.path.join(out_dir, name)
    try:
        if path.lower().endswith(".png"):
            shutil.copyfile(path, dst)
        else:
            shutil.copyfile(iconlib.convert_to_png(path), dst)
        look = iconlib.analyze(iconlib.flatten(iconlib.load_small(dst, 128)))
        return dst, look
    except Exception as exc:
        iconlib.warn(f"could not read icon {path}: {exc}")
        return None, None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", help="the app's project folder")
    ap.add_argument("--out", default="icon-work", help="output folder (default ./icon-work)")
    ap.add_argument("--lookup", action="store_true", help="fetch the public App Store listing by bundle id")
    ap.add_argument("--country", default="us")
    args = ap.parse_args()
    if not os.path.isdir(args.project):
        print(f"error: {args.project} is not a folder", file=sys.stderr)
        return 2
    os.makedirs(args.out, exist_ok=True)
    p = scan(args.project)

    # current icon: the largest raster among the app icon sets
    current = None
    if p["icons"]:
        best = max(p["icons"], key=lambda i: os.path.getsize(i["path"]))
        dst, look = measure_icon(best["path"], args.out, "current-icon.png")
        if dst:
            current = {"file": dst, "source": rel(best["path"], args.project), "look": look}
    p["current_icon"] = current

    if args.lookup:
        store = None
        for bid in p["ids"]:
            try:
                store = store_lookup(bid, args.country)
            except Exception as exc:
                iconlib.warn(f"App Store lookup failed: {exc}")
                break
            if store:
                break
        if store:
            p["store"] = {k: store.get(k) for k in ("trackName", "primaryGenreName", "genres", "sellerName",
                                                    "userRatingCount", "averageUserRating", "trackViewUrl",
                                                    "trackId", "description")}
            if not current:
                try:
                    url = store["artworkUrl512"].rsplit("/", 1)[0] + "/1024x1024bb.png"
                    dst = os.path.join(args.out, "current-icon.png")
                    urllib.request.urlretrieve(url, dst)
                    look = iconlib.analyze(iconlib.flatten(iconlib.load_small(dst, 128)))
                    p["current_icon"] = {"file": dst, "source": "App Store", "look": look}
                except Exception as exc:
                    iconlib.warn(f"could not download the store icon: {exc}")
        elif p["ids"]:
            p["notes"].append("No App Store listing found for the bundle id (unreleased, or another storefront).")

    with open(os.path.join(args.out, "app-profile.json"), "w", encoding="utf-8") as fh:
        json.dump(p, fh, indent=1, ensure_ascii=False, default=str)
    md = report(p, args.project)
    with open(os.path.join(args.out, "app-profile.md"), "w", encoding="utf-8") as fh:
        fh.write(md)
    print(md)
    print(f"-> {os.path.join(args.out, 'app-profile.md')}")
    return 0


def report(p, root):
    L = ["# App profile", ""]
    L.append(f"- **Name(s):** {', '.join(p['names'][:6]) or 'not found: ask the user'}")
    L.append(f"- **Platforms:** {', '.join(p['platforms']) or 'not detected'}")
    L.append(f"- **Bundle / application id:** {', '.join(p['ids'][:5]) or 'not found'}")
    if p["categories"]:
        L.append(f"- **Declared category:** {', '.join(p['categories'])}")
    st = p.get("store")
    if st:
        L.append(f"- **App Store:** {st['trackName']} · {st['primaryGenreName']} · {st.get('userRatingCount') or 0:,} "
                 f"ratings · id {st['trackId']}")
    L.append("")
    cur = p.get("current_icon")
    L += ["## Current icon", ""]
    if cur:
        k = cur["look"]
        L.append(f"`{cur['file']}` (from {cur['source']}). **Open it and look at it.**")
        L.append(f"- ground {k['ground']} ({k['ground_family']}), mark {k['glyph']} ({k['glyph_family']}), "
                 f"mark spans {k['glyph_width']:.0%}×{k['glyph_height']:.0%}, contrast {k['contrast']:.1f}:1, "
                 f"fine detail {k['thin_detail']:.0%}")
        L.append("- palette: " + ", ".join(f"{hx} {share:.0%}" for hx, share in k["palette"]))
        L.append("- This is the equity question: which of these (colour, letter, object) do existing users "
                 "recognise the app by? Keep that, redraw the rest.")
    else:
        L.append("No icon found in the project. Treat this as a new design; ask whether a logo exists elsewhere.")
    for item in p["layered_icons"][:6]:
        L.append(f"- layered icon: {item['kind']} at `{item['path']}`")
    L.append("")
    L += ["## Brand colours in the product", ""]
    if p["colorsets"]:
        seen = set()
        for c in p["colorsets"][:24]:
            key = (c["name"], c["hex"])
            if key in seen:
                continue
            seen.add(key)
            L.append(f"- `{c['name']}` {c['hex']}{' (dark)' if c['dark'] else ''} · {iconlib.hue_name(_rgb(c['hex'])) if re.match(r'#[0-9A-F]{6}$', c['hex']) else ''}")
    if p.get("source_colours"):
        L.append("")
        L.append("Most used colour literals in theme/colour source files: " +
                 ", ".join(f"{c['hex']} ×{c['uses']} ({c['family']})" for c in p["source_colours"][:12]))
        L.append("")
        L.append("Files: " + ", ".join(f"`{f}`" for f in p["colour_files"]))
    if not p["colorsets"] and not p.get("source_colours"):
        L.append("None found. Take the palette from the screenshots or ask the user.")
    L.append("")
    if p["fonts"]:
        L += ["## Fonts shipped", "", ", ".join(p["fonts"][:12]), ""]
    L += ["## What the app says about itself", ""]
    if st and st.get("description"):
        L.append("Store description (start): " + " ".join(st["description"].split())[:700])
        L.append("")
    for key in ("name", "title", "subtitle", "short_description", "promotional_text", "keywords"):
        if p["listing"].get(key):
            L.append(f"- **{key}:** {' '.join(p['listing'][key].split())[:300]}")
    for key in ("description", "full_description"):
        if p["listing"].get(key):
            L.append(f"- **{key}:** {' '.join(p['listing'][key].split())[:700]}")
    if p["listing"].get("listing_file"):
        L.append(f"- listing file: `{p['listing']['listing_file']}` (read it)")
    if p["readme"]:
        L.append(f"- README (start): {' '.join(p['readme'].split())[:400]}")
    if len(L) and L[-1] == "":
        pass
    L.append("")
    L += ["## Look at these before designing", ""]
    if p["screenshots"]:
        L.append("Screenshots / store images (largest first). Open 3–5 of them: the icon is the front door of *this* UI.")
        for s in p["screenshots"]:
            L.append(f"- `{s}`")
    else:
        L.append("No screenshots found. Ask the user for a few, or run the app.")
    for d in p["design_refs"][:10]:
        L.append(f"- design file: `{d}`")
    for n in p["notes"]:
        L.append(f"- note: {n}")
    L.append("")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())

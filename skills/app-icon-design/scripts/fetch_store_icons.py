#!/usr/bin/env python3
"""Download real App Store icons for competitor research and measure them.

Uses Apple's public iTunes Search API (no key, no account). Three groups of apps:

  --term   "iptv player"        direct competitors: what a user sees next to you in search results
  --name   "Netflix" "Plex"     benchmarks: the best-designed apps of the wider category (the quality bar)
  --chart  entertainment        the category's top charts: what the category looks like at large
  --id     1234567890           a specific app (e.g. the app being redesigned)

  python3 fetch_store_icons.py --term "iptv player" --term "m3u player" \\
      --name Netflix --name "Apple TV" --name "Disney+" --name Plex --name Infuse \\
      --chart entertainment --out research

Writes into --out:
  icons/<group>-<slug>.png   512 px icons exactly as the store shows them (square, unmasked)
  competitors.json           name, seller, ratings, genre, group + measured ground/glyph colours and proportions
  competitors.md             the same as a readable table with category statistics
  competitors.png            contact sheet (needs a Chromium-based browser) - LOOK AT THIS before designing

Nothing about your project is sent anywhere: only the search terms you pass.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.dont_write_bytecode = True  # keep the skill folder clean (no __pycache__)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iconlib  # noqa: E402

API = "https://itunes.apple.com"
UA = {"User-Agent": "app-icon-design-skill"}
ENTITY = {"ios": "software", "ipad": "iPadSoftware", "tvos": "tvSoftware", "mac": "macSoftware"}
GENRES = {
    "books": 6018, "business": 6000, "developer-tools": 6026, "education": 6017, "entertainment": 6016,
    "finance": 6015, "food-drink": 6023, "games": 6014, "graphics-design": 6027, "health-fitness": 6013,
    "lifestyle": 6012, "medical": 6020, "music": 6011, "navigation": 6010, "news": 6009, "photo-video": 6008,
    "productivity": 6007, "reference": 6006, "shopping": 6024, "social-networking": 6005, "sports": 6004,
    "travel": 6003, "utilities": 6002, "weather": 6001, "kids": 36,
}


def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as fh:
        return json.loads(fh.read().decode("utf-8"))


def search(term, country, entity, limit):
    q = urllib.parse.urlencode({"term": term, "country": country, "entity": entity, "limit": limit})
    return get_json(f"{API}/search?{q}").get("results", [])


def lookup(ids, country):
    q = urllib.parse.urlencode({"id": ",".join(str(i) for i in ids), "country": country})
    return get_json(f"{API}/lookup?{q}").get("results", [])


def chart(genre, country, limit):
    gid = GENRES.get(genre, genre)
    feed = get_json(f"{API}/{country}/rss/topfreeapplications/limit={limit}/genre={gid}/json")
    entries = feed.get("feed", {}).get("entry", [])
    if isinstance(entries, dict):
        entries = [entries]
    ids = [e["id"]["attributes"]["im:id"] for e in entries]
    by_id = {str(r.get("trackId")): r for r in lookup(ids, country)} if ids else {}
    return [by_id[i] for i in ids if i in by_id]


def icon_url(result, size=512):
    url = result.get("artworkUrl512") or result.get("artworkUrl100") or ""
    if "/" not in url:
        return None
    return url.rsplit("/", 1)[0] + f"/{size}x{size}bb.png"


def download(url, path):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as fh, open(path, "wb") as out:
        out.write(fh.read())


def record(result, group, query):
    return {
        "id": result.get("trackId"),
        "name": result.get("trackName") or result.get("trackCensoredName") or "?",
        "seller": result.get("sellerName") or result.get("artistName"),
        "genre": result.get("primaryGenreName"),
        "ratings": result.get("userRatingCount") or 0,
        "rating": round(result.get("averageUserRating") or 0, 2),
        "price": result.get("formattedPrice"),
        "url": result.get("trackViewUrl"),
        "group": group,
        "query": query,
        "_icon_url": icon_url(result),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--term", action="append", default=[], help="search term for direct competitors (repeatable)")
    ap.add_argument("--name", action="append", default=[], help="benchmark app by name: best match is used (repeatable)")
    ap.add_argument("--id", action="append", default=[], help="App Store numeric id (repeatable)")
    ap.add_argument("--chart", action="append", default=[],
                    help="top free chart of a genre: " + ", ".join(sorted(GENRES)) + " (repeatable)")
    ap.add_argument("--country", default="us", help="storefront, e.g. us, gb, de, tr (default us)")
    ap.add_argument("--platform", default="ios", choices=sorted(ENTITY), help="default ios")
    ap.add_argument("--limit", type=int, default=12, help="apps kept per search term (default 12)")
    ap.add_argument("--chart-limit", type=int, default=24, help="apps per chart (default 24)")
    ap.add_argument("--min-ratings", type=int, default=0, help="drop search results with fewer ratings")
    ap.add_argument("--out", default="research", help="output folder (default ./research)")
    ap.add_argument("--no-sheet", action="store_true", help="skip the contact sheet")
    args = ap.parse_args()
    if not (args.term or args.name or args.id or args.chart):
        ap.error("give at least one --term, --name, --id or --chart")

    entity = ENTITY[args.platform]
    apps, seen = [], set()

    def add(result, group, query):
        key = result.get("trackId")
        if not key or key in seen or not icon_url(result):
            return False
        seen.add(key)
        apps.append(record(result, group, query))
        return True

    try:
        if args.id:
            for r in lookup(args.id, args.country):
                add(r, "own", "id")
        for name in args.name:  # benchmarks first so a famous app is never filed as a mere search hit
            hits = search(name, args.country, entity, 5)
            exact = [h for h in hits if (h.get("trackName") or "").lower().startswith(name.lower())]
            pick = (exact or hits)[:1]
            if not pick:
                iconlib.warn(f"no App Store result for benchmark {name!r}")
            for r in pick:
                add(r, "benchmark", name)
        for term in args.term:
            hits = search(term, args.country, entity, max(args.limit * 3, 25))
            hits = [h for h in hits if (h.get("userRatingCount") or 0) >= args.min_ratings]
            kept = 0
            for r in hits:  # the store's own relevance order: this is the shelf the user will sit on
                if kept >= args.limit:
                    break
                kept += add(r, "direct", term)
        for genre in args.chart:
            for r in chart(genre, args.country, args.chart_limit):
                add(r, "chart", genre)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        print(f"error: could not reach the App Store API ({exc}).\n"
              "If this environment has no network access, collect icons another way: ask the user for "
              "competitor names/screenshots, or use a web search/fetch tool and save icons as PNG into "
              f"{os.path.join(args.out, 'icons')}/, then run icon_lineup.py with --refs.", file=sys.stderr)
        return 2

    icons_dir = os.path.join(args.out, "icons")
    os.makedirs(icons_dir, exist_ok=True)
    kept = []
    for app in apps:
        url = app.pop("_icon_url")
        path = os.path.join(icons_dir, f"{app['group']}-{iconlib.slugify(app['name'])}-{app['id']}.png")
        try:
            if not os.path.exists(path):
                download(url, path)
            px = iconlib.load_small(path, 96)
            px = iconlib.flatten(px)
            m = iconlib.analyze(px)
            app["icon"] = os.path.relpath(path, args.out)
            app["look"] = {k: m[k] for k in ("ground", "ground_family", "ground_lightness", "ground_chroma",
                                             "ground_gradient", "glyph", "glyph_family", "glyph_coverage",
                                             "glyph_width", "glyph_height", "contrast", "thin_detail", "palette")}
            app["sig"] = [[round(v, 4) for v in lab] for lab in iconlib.signature(px)]
            kept.append(app)
        except Exception as exc:  # one bad download must not sink the research
            iconlib.warn(f"skipped {app['name']}: {exc}")
    if not kept:
        print("error: no icons could be downloaded", file=sys.stderr)
        return 2

    with open(os.path.join(args.out, "competitors.json"), "w", encoding="utf-8") as fh:
        json.dump({"country": args.country, "platform": args.platform, "apps": kept}, fh, indent=1, ensure_ascii=False)
    write_report(kept, os.path.join(args.out, "competitors.md"))
    print(f"{len(kept)} icons -> {icons_dir}")
    print(f"data    -> {os.path.join(args.out, 'competitors.json')}")
    print(f"report  -> {os.path.join(args.out, 'competitors.md')}")
    if not args.no_sheet:
        try:
            import icon_lineup
            sheet = icon_lineup.contact_sheet(kept, args.out, os.path.join(args.out, "competitors.png"))
            print(f"sheet   -> {sheet}   <- open this image and study it before designing")
        except Exception as exc:
            iconlib.warn(f"contact sheet not built ({exc}); open the PNGs in {icons_dir} directly")
    return 0


def stats(apps):
    def share(key):
        counts = {}
        for a in apps:
            counts[a["look"][key]] = counts.get(a["look"][key], 0) + 1
        return sorted(counts.items(), key=lambda kv: -kv[1])
    n = len(apps)
    dark = sum(1 for a in apps if a["look"]["ground_lightness"] < 0.35)
    light = sum(1 for a in apps if a["look"]["ground_lightness"] > 0.85)
    widths = sorted(a["look"]["glyph_width"] for a in apps)
    return {"n": n, "ground": share("ground_family"), "glyph": share("glyph_family"), "dark": dark, "light": light,
            "median_width": widths[n // 2], "gradient": sum(1 for a in apps if a["look"]["ground_gradient"] > 0.06)}


def write_report(apps, path):
    lines = ["# Competitor icons", "",
             "Measured automatically; the numbers support what you see on the contact sheet, they do not replace it.",
             ""]
    for group, title in (("own", "The app itself"), ("benchmark", "Benchmarks (the quality bar)"),
                         ("direct", "Direct competitors (the shelf)"), ("chart", "Category chart")):
        rows = [a for a in apps if a["group"] == group]
        if not rows:
            continue
        s = stats(rows)
        lines += [f"## {title}", ""]
        lines.append(f"{s['n']} apps. Ground colours: " + ", ".join(f"{k} {v}" for k, v in s["ground"][:6]) +
                     f". Dark grounds {s['dark']}/{s['n']}, light {s['light']}/{s['n']}, "
                     f"with gradient {s['gradient']}/{s['n']}. Median glyph width {s['median_width']:.0%} of canvas.")
        lines += ["", "| App | Ratings | Ground | Glyph | Glyph w×h | Contrast | File |", "|---|---:|---|---|---|---:|---|"]
        for a in sorted(rows, key=lambda r: -r["ratings"]) if group != "chart" else rows:
            k = a["look"]
            lines.append(f"| {a['name'][:44]} | {a['ratings']:,} | {k['ground_family']} {k['ground']} | "
                         f"{k['glyph_family']} {k['glyph']} | {k['glyph_width']:.0%}×{k['glyph_height']:.0%} | "
                         f"{k['contrast']:.1f} | {a['icon']} |")
        lines.append("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())

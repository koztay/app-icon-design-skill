#!/usr/bin/env python3
"""Audit app-icon candidates: the measurable part of "does this look professional".

  python3 icon_audit.py concept-a.svg concept-b.svg --competitors research/competitors.json

Checks the SVG source (structure, hairlines, ghost strokes, live text, layers) and the rendered pixels
(full bleed, glyph size and weight, contrast, detail that dies at Home Screen size, depth, palette) and
compares the result with the fetched category (look-alikes, colour crowding, benchmark proportions).

FAIL = fix before showing anyone. WARN = look at it and decide. The audit cannot see whether the idea is good:
that is what the lineup sheets and the blind review are for.

Exit code 1 when any candidate has a FAIL (use --no-fail to always exit 0).
"""
import argparse
import json
import os
import re
import sys
import tempfile
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True  # keep the skill folder clean (no __pycache__)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iconlib  # noqa: E402

LAYER_IDS = ("background", "midground", "foreground")


def local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def num(value, default=None):
    m = re.match(r"\s*(-?\d*\.?\d+)", str(value or ""))
    return float(m.group(1)) if m else default


def style_of(el):
    props = dict(el.attrib)
    for part in (el.get("style") or "").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            props[k.strip()] = v.strip()
    return props


def audit_svg(path):
    """Static checks on the SVG source. Returns (findings, info)."""
    out, info = [], {}
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        return [("FAIL", f"SVG does not parse: {exc}")], info
    vb = [float(v) for v in re.split(r"[ ,]+", (root.get("viewBox") or "").strip()) if v]
    if len(vb) != 4:
        out.append(("FAIL", "no viewBox. Use viewBox=\"0 0 1024 1024\"."))
        vb = [0, 0, 1024, 1024]
    w, h = vb[2], vb[3]
    info["canvas"] = (w, h)
    if abs(w - h) > 0.5:
        out.append(("FAIL", f"canvas is {w:g}×{h:g}; an app icon master must be square (1024×1024)."))
    elif w != 1024:
        out.append(("WARN", f"canvas is {w:g} px; draw the master on a 1024 grid so sizes map to store pixels."))

    tags = [local(el.tag) for el in root.iter()]
    if "text" in tags:
        out.append(("FAIL", "live <text>: fonts will not travel. Convert lettering to paths (or drop the lettering)."))
    if "image" in tags:
        out.append(("FAIL", "embedded <image>: the master must be pure vector."))
    if "foreignObject" in tags:
        out.append(("FAIL", "<foreignObject> does not render outside browsers."))

    # full-bleed opaque ground as the first painted element
    painted = [el for el in root.iter() if local(el.tag) in ("rect", "path", "circle", "ellipse", "polygon")]
    in_defs = set()
    for d in root.iter():
        if local(d.tag) in ("defs", "clipPath", "mask", "symbol", "pattern", "filter"):
            for el in d.iter():
                in_defs.add(el)
    painted = [el for el in painted if el not in in_defs]
    first = painted[0] if painted else None
    full = False
    if first is not None and local(first.tag) == "rect":
        fw, fh = num(first.get("width"), 0), num(first.get("height"), 0)
        if str(first.get("width")).strip().endswith("%"):
            fw = w * fw / 100
        if str(first.get("height")).strip().endswith("%"):
            fh = h * fh / 100
        full = fw >= w - 0.5 and fh >= h - 0.5 and num(first.get("rx"), 0) == 0
    if not full:
        out.append(("WARN", "the first shape is not a full-canvas square <rect>. The ground must be opaque and "
                            "full-bleed with square corners: the system applies the mask."))

    # strokes: hairlines and ghost lines
    thin, ghost = [], []
    parent = {child: par for par in root.iter() for child in par}

    def inherited(el):
        chain, st = [], {}
        while el is not None:
            chain.append(el)
            el = parent.get(el)
        opacity = 1.0
        for node in reversed(chain):
            props = style_of(node)
            opacity *= num(props.get("opacity"), 1.0)
            for key in ("stroke", "stroke-width", "stroke-opacity", "fill"):
                if key in props:
                    st[key] = props[key]
        st["opacity"] = opacity
        return st

    for el in painted:
        st = inherited(el)
        stroke = st.get("stroke")
        if not stroke or stroke == "none":
            continue
        sw = num(st.get("stroke-width"), 1.0)
        op = num(st.get("stroke-opacity"), 1.0) * num(st.get("opacity"), 1.0)
        if sw / w < 0.012:
            thin.append(sw)
        if op < 0.45 and st.get("fill") in (None, "none"):
            ghost.append(op)
    if thin:
        out.append(("WARN", f"{len(thin)} stroke(s) thinner than 1.2 % of the canvas (min {min(thin):g} px on "
                            f"{w:g}): under 1 px at 60 pt. Thicken to ≥ 2.5 % or remove."))
    if ghost:
        out.append(("WARN", f"{len(ghost)} low-opacity outline stroke(s) (opacity {min(ghost):.2f}): ghost "
                            "linework reads as noise at small sizes. Commit to it as a real shape or delete it."))

    ids = {el.get("id") for el in root if local(el.tag) == "g"}
    layers = [i for i in LAYER_IDS if i in ids]
    info["layers"] = layers
    if "background" not in layers or "foreground" not in layers:
        out.append(("INFO", "no top-level <g id=\"background\"> / <g id=\"foreground\"> groups: layered exports "
                            "(tvOS parallax, Android adaptive, Icon Composer) will need them."))
    info["gradients"] = sum(1 for t in tags if t in ("linearGradient", "radialGradient"))
    info["filters"] = tags.count("filter")
    info["shapes"] = len(painted)
    if len(painted) > 28:
        out.append(("WARN", f"{len(painted)} painted shapes. Top icons are usually built from fewer than a dozen; "
                            "check that each one is doing work."))
    return out, info


def audit_pixels(png, competitors):
    """Checks on the rendered icon. Returns (findings, metrics)."""
    out = []
    w, h, full = iconlib.read_png(png)
    px = iconlib.downscale(w, h, full, 128)
    n = len(px)
    # corners first: transparency or pre-rounded corners
    transparent = sum(1 for row in px for p in row if p[3] < 250) / (n * n)
    corner_alpha = min(px[0][0][3], px[0][n - 1][3], px[n - 1][0][3], px[n - 1][n - 1][3])
    if corner_alpha < 250:
        out.append(("FAIL", "transparent corners: the icon is pre-masked or has no full-bleed ground. Deliver a "
                            "full square; iOS, tvOS, macOS and Android apply their own masks."))
    elif transparent > 0.002:
        out.append(("FAIL", f"{transparent:.1%} of the icon is transparent. App Store icons must be fully opaque."))
    flat = iconlib.flatten(px)
    m = iconlib.analyze(flat)

    def lab(p):
        return iconlib.oklab(p[:3])
    inner = lab(flat[n // 8][n // 8])
    for cy, cx in ((1, 1), (1, n - 2), (n - 2, 1), (n - 2, n - 2)):
        c = lab(flat[cy][cx])
        iy, ix = (n // 8 if cy == 1 else n - 1 - n // 8), (n // 8 if cx == 1 else n - 1 - n // 8)
        inner = lab(flat[iy][ix])
        if iconlib.delta(c, inner) > 0.25:
            out.append(("FAIL", "the corners differ sharply from the ground just inside them: it looks like rounded "
                                "corners or a frame were drawn into the artwork. Remove them."))
            break

    gw, gh, cov = m["glyph_width"], m["glyph_height"], m["glyph_coverage"]
    big = max(gw, gh)
    if cov < 0.01:
        out.append(("FAIL", "no glyph found: the ground and the mark are almost the same colour."))
    else:
        if m["edge_touch"] > 0.10:
            out.append(("WARN", f"artwork touches {m['edge_touch']:.0%} of the outer frame. Shapes that run off the "
                                "canvas read as a cropped screenshot unless that is clearly the idea; important "
                                "content also gets clipped by the mask."))
        elif big < 0.46:
            out.append(("WARN", f"the mark spans only {big:.0%} of the canvas. It will look timid on a Home Screen: "
                                "most top icons fill 55–80 %."))
        elif big > 0.90 and m["edge_touch"] <= 0.10:
            out.append(("WARN", f"the mark spans {big:.0%} of the canvas with no bleed: it is crowding the mask. "
                                "Leave ≥ 8–10 % margin or commit to a full bleed."))
        if cov < 0.08:
            out.append(("WARN", f"the mark covers {cov:.0%} of the area: thin or small. Icons need mass; aim for "
                                "roughly 15–40 % for a single glyph."))
        if m["contrast"] < 2.2:
            out.append(("FAIL", f"mark/ground contrast {m['contrast']:.1f}:1. It will dissolve at small sizes "
                                "and in sunlight. Aim for 3:1 or more (most benchmarks sit at 3–12:1)."))
        elif m["contrast"] < 3.0:
            out.append(("WARN", f"mark/ground contrast {m['contrast']:.1f}:1 is on the soft side; compare on the "
                                "home sheet."))
        if m["thin_detail"] > 0.30:
            out.append(("WARN", f"{m['thin_detail']:.0%} of the mark is detail finer than ~1.6 % of the canvas "
                                "(< 1 px at 60 pt). It will turn to mush on the Home Screen: thicken or simplify."))
        dx, dy = m["glyph_centre"][0] - 0.5, m["glyph_centre"][1] - 0.5
        if abs(dx) > 0.06 or abs(dy) > 0.07:
            out.append(("WARN", f"the mark's visual weight sits {abs(dx):.0%} {'right' if dx > 0 else 'left'} and "
                                f"{abs(dy):.0%} {'low' if dy > 0 else 'high'} of centre. Fine if deliberate "
                                "(a play triangle needs a nudge right); otherwise recentre optically."))
    if m["ground_gradient"] < 0.015 and m["glyph_shading"] < 0.02:
        out.append(("INFO", "completely flat: one ground colour, one mark colour. That can be right (several "
                            "benchmarks are flat) but then proportion and colour must carry everything. "
                            "Check the peer sheet: if neighbours look richer, add considered light."))
    L, C = m["ground_lightness"], m["ground_chroma"]
    if 0.38 < L < 0.72 and 0.03 < C < 0.09:
        out.append(("WARN", f"the ground ({m['ground']}) is mid-light and low-chroma: it reads muddy next to "
                            "saturated or true-dark icons. Push it darker, lighter or more saturated."))
    families = {iconlib.hue_name(_rgb(hx)) for hx, share in m["palette"] if share >= 0.04} - {"black", "white", "grey"}
    if len(families) > 3:
        out.append(("WARN", f"{len(families)} colour families ({', '.join(sorted(families))}). Unless the rainbow is "
                            "the idea, hold to one hero hue plus neutrals."))

    if competitors:
        sig = iconlib.signature(flat)
        near = []
        for a in competitors:
            try:
                if not a.get("sig"):
                    a["sig"] = iconlib.signature(iconlib.flatten(iconlib.load_small(a["path"], 96)))
                near.append((iconlib.signature_distance(sig, a["sig"]), a["name"]))
            except Exception:
                continue
        near.sort()
        m["nearest"] = [(round(d, 3), name) for d, name in near[:3]]
        if near and near[0][0] < 0.075:
            out.append(("WARN", f"very close in overall look to “{near[0][1]}” (distance {near[0][0]:.3f}). "
                                "Put them side by side: users must never confuse the two."))
        direct = [a for a in competitors if a.get("group") == "direct" and a.get("look")]
        if len(direct) >= 6:
            same = sum(1 for a in direct if a["look"]["ground_family"] == m["ground_family"])
            m["shelf_same_ground"] = (same, len(direct))
            if same / len(direct) >= 0.4:
                out.append(("WARN", f"{same} of {len(direct)} direct competitors already use a {m['ground_family']} "
                                    "ground. You will blend into the shelf; consider owning a different colour."))
            elif same == 0:
                out.append(("INFO", f"no direct competitor uses a {m['ground_family']} ground: the colour is yours "
                                    "on this shelf."))
    return out, m


def _rgb(hx):
    return tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("icons", nargs="+", help="candidate icons (.svg preferred, .png accepted)")
    ap.add_argument("--competitors", help="competitors.json from fetch_store_icons.py")
    ap.add_argument("--json", help="also write the full metrics to this file")
    ap.add_argument("--no-fail", action="store_true", help="always exit 0")
    args = ap.parse_args()

    competitors = []
    if args.competitors:
        base = os.path.dirname(os.path.abspath(args.competitors))
        with open(args.competitors, encoding="utf-8") as fh:
            for a in json.load(fh).get("apps", []):
                a["path"] = os.path.join(base, a["icon"])
                if os.path.exists(a["path"]) and a.get("group") != "own":
                    competitors.append(a)

    tmp = tempfile.mkdtemp(prefix="icon-audit-")
    failed, report = False, {}
    for path in args.icons:
        findings, info = [], {}
        if path.lower().endswith(".svg"):
            findings, info = audit_svg(path)
            png = os.path.join(tmp, iconlib.slugify(os.path.basename(path)) + ".png")
            try:
                iconlib.render_svg(path, png, 512)
            except Exception as exc:
                findings.append(("FAIL", f"could not render: {exc}"))
                png = None
        else:
            png = path
        metrics = {}
        if png:
            more, metrics = audit_pixels(png, competitors)
            findings += more
        order = {"FAIL": 0, "WARN": 1, "INFO": 2}
        findings.sort(key=lambda f: order[f[0]])
        fails = sum(1 for f in findings if f[0] == "FAIL")
        warns = sum(1 for f in findings if f[0] == "WARN")
        failed = failed or fails > 0
        print(f"\n== {path}")
        if metrics:
            print(f"   ground {metrics['ground']} ({metrics['ground_family']}, L {metrics['ground_lightness']:.2f}, "
                  f"gradient {metrics['ground_gradient']:.2f})   mark {metrics['glyph']} ({metrics['glyph_family']})")
            print(f"   mark {metrics['glyph_width']:.0%} × {metrics['glyph_height']:.0%} of canvas, covers "
                  f"{metrics['glyph_coverage']:.0%}, contrast {metrics['contrast']:.1f}:1, fine detail "
                  f"{metrics['thin_detail']:.0%}, shading {metrics['glyph_shading']:.2f}")
            if info:
                print(f"   {info.get('shapes', '?')} shapes, {info.get('gradients', 0)} gradients, "
                      f"{info.get('filters', 0)} filters, layers: {', '.join(info.get('layers') or []) or 'none'}")
            if metrics.get("nearest"):
                print("   nearest real icons: " + ", ".join(f"{name} ({d})" for d, name in metrics["nearest"]))
        for level, msg in findings:
            print(f"   [{level}] {msg}")
        print(f"   -> {fails} fail, {warns} warn" + ("" if fails or warns else "  (clean: now judge it on the lineup sheets)"))
        report[path] = {"findings": findings, "metrics": metrics, "svg": info}
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=1, ensure_ascii=False)
    return 0 if (args.no_fail or not failed) else 1


if __name__ == "__main__":
    sys.exit(main())

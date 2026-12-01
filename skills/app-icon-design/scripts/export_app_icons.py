#!/usr/bin/env python3
"""Export an approved icon master to the files each platform needs.

  python3 export_app_icons.py icon.svg --platforms ios tvos android macos web --out export
  python3 export_app_icons.py icon.svg --dark icon-dark.svg --tinted icon-tinted.svg --platforms ios

Master: a square 1024 SVG, full-bleed, square corners. For layered platforms give it top-level groups
<g id="background">, optional <g id="midground">, and <g id="foreground">; they are exported separately.

  ios      AppIcon.appiconset (single 1024 px universal icon, opaque RGB; + dark / tinted appearances if given)
  macos    AppIcon-macOS.appiconset, 16–1024 px, drawn on the macOS grid with the rounded shape and shadow
  tvos     layered App Icon image stacks (400×240 @1x/@2x and 1280×768) for the Brand Assets folder
  android  adaptive icon (foreground / background / monochrome), legacy mipmaps, 512 px Play Store icon
  web      favicon / touch-icon PNG set
  layers   the separated layers as SVG and 1024 px PNG (for Icon Composer, Figma or motion work)

The 1024 px marketing icon is written without an alpha channel, as App Store Connect requires.
"""
import argparse
import copy
import json
import os
import sys
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True  # keep the skill folder clean (no __pycache__)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iconlib  # noqa: E402

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
LAYERS = ("background", "midground", "foreground")
INFO = {"author": "app-icon-design-skill", "version": 1}


def local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
        fh.write("\n")


def split_layers(svg_path, out_dir):
    """Write one SVG per top-level layer group (defs are kept in each). Returns {layer: path}."""
    tree = ET.parse(svg_path)
    root = tree.getroot()
    found = [el.get("id") for el in root if local(el.tag) == "g" and el.get("id") in LAYERS]
    out = {}
    if "background" not in found or "foreground" not in found:
        return out
    os.makedirs(out_dir, exist_ok=True)
    for name in LAYERS:
        if name not in found:
            continue
        layer = copy.deepcopy(root)
        for el in list(layer):
            if local(el.tag) == "g" and el.get("id") in LAYERS and el.get("id") != name:
                layer.remove(el)
        path = os.path.join(out_dir, f"{name}.svg")
        ET.ElementTree(layer).write(path, encoding="utf-8", xml_declaration=True)
        out[name] = path
    return out


def inner(svg_path):
    """The SVG's children as a string plus its viewBox size, for re-framing inside another canvas."""
    root = ET.parse(svg_path).getroot()
    vb = [float(v) for v in (root.get("viewBox") or "0 0 1024 1024").replace(",", " ").split()]
    body = "".join(ET.tostring(el, encoding="unicode") for el in root)
    return body, vb[2], vb[3]


def framed(svg_path, out_path, width, height, scale, mode="contain", extra_defs="", wrap=("", "")):
    """Place a square master on a width×height canvas. scale is relative to `contain` (fit) or `cover` (fill)."""
    body, w, h = inner(svg_path)
    base = min(width / w, height / h) if mode == "contain" else max(width / w, height / h)
    k = base * scale
    tx, ty = (width - w * k) / 2, (height - h * k) / 2
    svg = (f'<svg xmlns="{SVG_NS}" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {width} {height}">'
           f'{extra_defs}{wrap[0]}<g transform="translate({tx:.3f} {ty:.3f}) scale({k:.6f})">{body}</g>{wrap[1]}</svg>')
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(svg)
    return out_path


def wrap_raster(path, out_svg):
    """Embed a raster master (PNG, or anything sips can convert) in a 1024 SVG so the same pipeline applies."""
    import base64
    if not path.lower().endswith(".png"):
        path = iconlib.convert_to_png(path)
    with open(path, "rb") as fh:
        b64 = base64.b64encode(fh.read()).decode()
    with open(out_svg, "w", encoding="utf-8") as fh:
        fh.write('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                 'viewBox="0 0 1024 1024"><image width="1024" height="1024" preserveAspectRatio="xMidYMid slice" '
                 f'href="data:image/png;base64,{b64}" xlink:href="data:image/png;base64,{b64}"/></svg>')
    return out_svg


def png(svg_path, out_path, width, height=None, opaque=False):
    iconlib.render_svg(svg_path, out_path, width, height or width)
    if opaque:
        w, h, px = iconlib.read_png(out_path)
        if any(p[3] < 255 for row in px for p in row):
            iconlib.warn(f"{os.path.basename(out_path)}: transparent pixels were flattened onto black; "
                         "give the master a full-bleed opaque ground.")
            px = iconlib.flatten(px, (0, 0, 0))
        iconlib.write_png(out_path, w, h, px, alpha=False)
    return out_path


# ----------------------------------------------------------------------------- platforms

def export_ios(args, out):
    d = os.path.join(out, "ios", f"{args.name}.appiconset")
    images = [{"filename": "icon-1024.png", "idiom": "universal", "platform": "ios", "size": "1024x1024"}]
    png(args.master, os.path.join(d, "icon-1024.png"), 1024, opaque=True)
    if args.dark:
        png(args.dark, os.path.join(d, "icon-1024-dark.png"), 1024)
        images.append({"appearances": [{"appearance": "luminosity", "value": "dark"}],
                       "filename": "icon-1024-dark.png", "idiom": "universal", "platform": "ios",
                       "size": "1024x1024"})
    if args.tinted:
        png(args.tinted, os.path.join(d, "icon-1024-tinted.png"), 1024, opaque=True)
        images.append({"appearances": [{"appearance": "luminosity", "value": "tinted"}],
                       "filename": "icon-1024-tinted.png", "idiom": "universal", "platform": "ios",
                       "size": "1024x1024"})
    write_json(os.path.join(d, "Contents.json"), {"images": images, "info": INFO})
    print(f"ios      {d}")


def export_macos(args, out, tmp):
    d = os.path.join(out, "macos", f"{args.name}-macOS.appiconset")
    defs = ('<defs><clipPath id="mac-shape"><rect x="100" y="100" width="824" height="824" rx="185" ry="185"/>'
            '</clipPath><filter id="mac-shadow" x="-20%" y="-20%" width="140%" height="140%">'
            '<feDropShadow dx="0" dy="10" stdDeviation="10" flood-color="#000" flood-opacity="0.3"/></filter></defs>')
    shaped = framed(args.master, os.path.join(tmp, "macos.svg"), 1024, 1024, 824 / 1024, extra_defs=defs,
                    wrap=('<g filter="url(#mac-shadow)"><g clip-path="url(#mac-shape)">', "</g></g>"))
    images = []
    for size in (16, 32, 128, 256, 512):
        for scale in (1, 2):
            name = f"icon_{size}x{size}{'@2x' if scale == 2 else ''}.png"
            png(shaped, os.path.join(d, name), size * scale)
            images.append({"filename": name, "idiom": "mac", "scale": f"{scale}x", "size": f"{size}x{size}"})
    write_json(os.path.join(d, "Contents.json"), {"images": images, "info": INFO})
    print(f"macos    {d}")


def export_tvos(args, out, layers, tmp):
    base = os.path.join(out, "tvos")
    stack_layers = [n for n in ("foreground", "midground", "background") if n in layers]  # front to back
    if not stack_layers:
        iconlib.warn("tvOS needs a layered master (<g id=\"background\"> and <g id=\"foreground\">). "
                     "Exporting a single-layer icon: it will not have the parallax effect.")
        layers = {"background": args.master}
        stack_layers = ["background"]
    names = {"foreground": "Front", "midground": "Middle", "background": "Back"}
    for stack, (w, h), scales in (("App Icon", (400, 240), (1, 2)), ("App Icon - App Store", (1280, 768), (1,))):
        sdir = os.path.join(base, f"{stack}.imagestack")
        write_json(os.path.join(sdir, "Contents.json"),
                   {"info": INFO, "layers": [{"filename": f"{names[n]}.imagestacklayer"} for n in stack_layers]})
        for n in stack_layers:
            ldir = os.path.join(sdir, f"{names[n]}.imagestacklayer")
            write_json(os.path.join(ldir, "Contents.json"), {"info": INFO})
            idir = os.path.join(ldir, "Content.imageset")
            images = []
            for scale in scales:
                fname = f"{names[n].lower()}{'@2x' if scale == 2 else ''}.png"
                if n == "background":
                    svg = framed(layers[n], os.path.join(tmp, f"tv-{n}.svg"), w, h, 1.0, mode="cover")
                else:
                    svg = framed(layers[n], os.path.join(tmp, f"tv-{n}.svg"), w, h, args.tv_scale, mode="contain")
                png(svg, os.path.join(idir, fname), w * scale, h * scale, opaque=(n == "background"))
                images.append({"filename": fname, "idiom": "tv", "scale": f"{scale}x"})
            write_json(os.path.join(idir, "Contents.json"), {"images": images, "info": INFO})
    # flat previews so the 5:3 crop can be looked at
    flat = framed(args.master, os.path.join(tmp, "tv-flat-bg.svg"), 1280, 768, 1.0, mode="cover")
    if "foreground" in layers and layers.get("background") != args.master:
        body_bg, _, _ = inner(framed(layers["background"], os.path.join(tmp, "tvp-bg.svg"), 1280, 768, 1.0, "cover"))
        parts = [body_bg]
        for n in ("midground", "foreground"):
            if n in layers:
                parts.append(inner(framed(layers[n], os.path.join(tmp, f"tvp-{n}.svg"), 1280, 768, args.tv_scale))[0])
        with open(flat, "w", encoding="utf-8") as fh:
            fh.write(f'<svg xmlns="{SVG_NS}" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1280 768">'
                     + "".join(parts) + "</svg>")
    png(flat, os.path.join(base, "preview-1280x768.png"), 1280, 768)
    print(f"tvos     {base}  (drag the two .imagestack folders into the target's Brand Assets; look at "
          "preview-1280x768.png to check the wide crop)")


def export_android(args, out, layers, tmp):
    base = os.path.join(out, "android", "res")
    dens = {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}
    adaptive = bool(layers)
    for name, k in dens.items():
        d = os.path.join(base, f"mipmap-{name}")
        legacy = round(48 * k)
        defs = ('<defs><clipPath id="legacy"><rect x="64" y="64" width="896" height="896" rx="200"/></clipPath></defs>')
        shaped = framed(args.master, os.path.join(tmp, "legacy.svg"), 1024, 1024, 896 / 1024, extra_defs=defs,
                        wrap=('<g clip-path="url(#legacy)">', "</g>"))
        png(shaped, os.path.join(d, "ic_launcher.png"), legacy)
        circ = framed(args.master, os.path.join(tmp, "round.svg"), 1024, 1024, 1.0,
                      extra_defs='<defs><clipPath id="rnd"><circle cx="512" cy="512" r="512"/></clipPath></defs>',
                      wrap=('<g clip-path="url(#rnd)">', "</g>"))
        png(circ, os.path.join(d, "ic_launcher_round.png"), legacy)
        if adaptive:
            size = round(108 * k)
            # the visible window of an adaptive icon is the inner 72/108 of the canvas
            fg_parts = [layers[n] for n in ("midground", "foreground") if n in layers]
            merged = os.path.join(tmp, "fg-merged.svg")
            with open(merged, "w", encoding="utf-8") as fh:
                fh.write(f'<svg xmlns="{SVG_NS}" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1024 1024">'
                         + "".join(inner(p)[0] for p in fg_parts) + "</svg>")
            png(framed(merged, os.path.join(tmp, "fg.svg"), 1024, 1024, 72 / 108),
                os.path.join(d, "ic_launcher_foreground.png"), size)
            png(framed(layers["background"], os.path.join(tmp, "bg.svg"), 1024, 1024, 1.0),
                os.path.join(d, "ic_launcher_background.png"), size, opaque=True)
            if args.tinted_glyph:
                png(framed(args.tinted_glyph, os.path.join(tmp, "mono.svg"), 1024, 1024, 72 / 108),
                    os.path.join(d, "ic_launcher_monochrome.png"), size)
    if adaptive:
        mono = '\n    <monochrome android:drawable="@mipmap/ic_launcher_monochrome"/>' if args.tinted_glyph else ""
        xml = ('<?xml version="1.0" encoding="utf-8"?>\n'
               '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
               '    <background android:drawable="@mipmap/ic_launcher_background"/>\n'
               f'    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>{mono}\n'
               '</adaptive-icon>\n')
        d = os.path.join(base, "mipmap-anydpi-v26")
        os.makedirs(d, exist_ok=True)
        for fname in ("ic_launcher.xml", "ic_launcher_round.xml"):
            with open(os.path.join(d, fname), "w", encoding="utf-8") as fh:
                fh.write(xml)
    else:
        iconlib.warn("no layer groups in the master: wrote legacy Android icons only (no adaptive icon).")
    png(args.master, os.path.join(out, "android", "play-store-512.png"), 512, opaque=True)
    print(f"android  {os.path.join(out, 'android')}")


def export_web(args, out, tmp):
    d = os.path.join(out, "web")
    rounded = framed(args.master, os.path.join(tmp, "web.svg"), 1024, 1024, 1.0,
                     extra_defs='<defs><clipPath id="web"><rect width="1024" height="1024" rx="230"/></clipPath></defs>',
                     wrap=('<g clip-path="url(#web)">', "</g>"))
    for size in (16, 32, 48):
        png(rounded, os.path.join(d, f"favicon-{size}.png"), size)
    png(args.master, os.path.join(d, "apple-touch-icon.png"), 180, opaque=True)
    for size in (192, 512):
        png(args.master, os.path.join(d, f"icon-{size}.png"), size, opaque=True)
    print(f"web      {d}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("master", help="approved icon master (.svg preferred; a square .png also works, without layers)")
    ap.add_argument("--platforms", nargs="+", default=["ios"],
                    choices=["ios", "macos", "tvos", "android", "web", "layers"])
    ap.add_argument("--dark", help="iOS dark-appearance variant (.svg; transparent ground allowed)")
    ap.add_argument("--tinted", help="iOS tinted-appearance variant (.svg; greyscale on black)")
    ap.add_argument("--tinted-glyph", help="Android monochrome layer (.svg; single-colour glyph, transparent ground)")
    ap.add_argument("--name", default="AppIcon", help="asset name (default AppIcon)")
    ap.add_argument("--tv-scale", type=float, default=0.86,
                    help="size of the mark on the tvOS 5:3 canvas relative to its height (default 0.86)")
    ap.add_argument("--out", default="export")
    args = ap.parse_args()

    import tempfile
    tmp = tempfile.mkdtemp(prefix="icon-export-")
    for attr in ("master", "dark", "tinted", "tinted_glyph"):
        path = getattr(args, attr)
        if path and not path.lower().endswith(".svg"):
            setattr(args, attr, wrap_raster(path, os.path.join(tmp, attr + ".svg")))
            if attr == "master":
                print("note     raster master: no separate layers, so tvOS gets a single-layer stack. "
                      "Supply at least 2048 px for crisp large sizes.")
    layers = split_layers(args.master, os.path.join(args.out, "layers"))
    if "layers" in args.platforms or layers:
        for name, path in layers.items():
            png(path, os.path.join(args.out, "layers", f"{name}-1024.png"), 1024, opaque=(name == "background"))
        if layers:
            print(f"layers   {os.path.join(args.out, 'layers')}  ({', '.join(layers)})")
    png(args.master, os.path.join(args.out, "icon-1024.png"), 1024, opaque=True)
    print(f"master   {os.path.join(args.out, 'icon-1024.png')}  (opaque RGB, App Store marketing icon)")
    if "ios" in args.platforms:
        export_ios(args, args.out)
    if "macos" in args.platforms:
        export_macos(args, args.out, tmp)
    if "tvos" in args.platforms:
        export_tvos(args, args.out, layers, tmp)
    if "android" in args.platforms:
        export_android(args, args.out, layers, tmp)
    if "web" in args.platforms:
        export_web(args, args.out, tmp)
    return 0


if __name__ == "__main__":
    sys.exit(main())

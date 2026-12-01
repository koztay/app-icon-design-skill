"""Shared helpers for the app-icon-design scripts. Dependency-free (Python 3.9+).

- rendering: SVG -> PNG with a renderer that supports gradients, filters and masks (app icons need them)
- raster: a small pure-Python PNG reader/writer, box downscale, OKLab colour maths
- analysis: ground/glyph separation, palette and a tiny perceptual signature for similarity checks
- html: the iOS "squircle" mask and page screenshots
"""
import math
import os
import re
import struct
import sys
import zlib

sys.dont_write_bytecode = True  # keep the skill folder clean (no __pycache__)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_png  # noqa: E402  (upstream renderer: chrome / rsvg-convert / inkscape / cairosvg / qlmanage)

# Renderers in order of fidelity for *icons*. cairosvg and Quick Look drop or mangle SVG filters
# (blur, drop shadows), so they come last and trigger a warning.
FAITHFUL = ["rsvg-convert", "chrome", "inkscape"]
_DEAD = set()  # backends that failed once in this process (a broken headless browser costs 90 s per try)
LOSSY = ["cairosvg", "qlmanage"]


def warn(msg):
    print(f"warning: {msg}", file=sys.stderr)


def slugify(text, fallback="icon"):
    s = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return s[:48] or fallback


# ----------------------------------------------------------------------------- rendering

def render_backends():
    have = render_png.available_backends()
    return [b for b in FAITHFUL + LOSSY if b in have]


def render_svg(svg_path, png_path, size, height=None):
    """Render an SVG to an exact-size PNG with the most faithful renderer available. Returns the backend."""
    height = height or size
    os.makedirs(os.path.dirname(os.path.abspath(png_path)) or ".", exist_ok=True)
    for backend in render_backends():
        if backend in _DEAD:
            continue
        if os.path.exists(png_path):
            os.remove(png_path)
        used = render_png.render(svg_path, png_path, size, height, backend=backend)
        if not used:
            _DEAD.add(backend)
        if used:
            if used in LOSSY:
                warn(f"rendered with {used}, which does not support SVG filters faithfully; shadows, glows "
                     "and blurs may be missing. Install Chrome/Chromium or librsvg (rsvg-convert).")
            return used
    raise RuntimeError("no SVG renderer found. Install Chrome/Chromium/Edge/Brave, librsvg (rsvg-convert), "
                       "Inkscape or `pip install cairosvg`.")


def to_png(path, out_dir, size=1024):
    """Return a PNG for an icon given as .svg or .png (SVGs are rendered at `size`)."""
    if path.lower().endswith(".png"):
        return path
    if path.lower().endswith((".jpg", ".jpeg")):
        return path
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, slugify(os.path.splitext(os.path.basename(path))[0]) + f"-{size}.png")
    render_svg(path, out, size)
    return out


# ----------------------------------------------------------------------------- PNG

def read_png(path):
    """Decode a non-interlaced PNG into (width, height, pixels) with pixels = list of rows of (r, g, b, a)."""
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path}: not a PNG file")
    pos, idat, plte, trns = 8, [], None, None
    width = height = depth = ctype = interlace = None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, depth, ctype, _c, _f, interlace = struct.unpack(">IIBBBBB", body)
        elif kind == b"PLTE":
            plte = body
        elif kind == b"tRNS":
            trns = body
        elif kind == b"IDAT":
            idat.append(body)
        elif kind == b"IEND":
            break
    if interlace:
        raise ValueError(f"{path}: interlaced PNGs are not supported")
    if depth not in (8, 16):
        raise ValueError(f"{path}: unsupported bit depth {depth}")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    bps = depth // 8
    bpp = channels * bps
    stride = width * bpp
    raw = zlib.decompress(b"".join(idat))
    rows, prev, p = [], bytearray(stride), 0
    for _ in range(height):
        f = raw[p]
        line = bytearray(raw[p + 1:p + 1 + stride])
        p += 1 + stride
        if f == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        rows.append(line)
    out = []
    for line in rows:
        if bps == 2:
            line = line[0::2]  # keep the high byte
        if ctype == 6:
            out.append([tuple(line[i:i + 4]) for i in range(0, width * 4, 4)])
        elif ctype == 2:
            out.append([(line[i], line[i + 1], line[i + 2], 255) for i in range(0, width * 3, 3)])
        elif ctype == 0:
            out.append([(v, v, v, 255) for v in line[:width]])
        elif ctype == 4:
            out.append([(line[i], line[i], line[i], line[i + 1]) for i in range(0, width * 2, 2)])
        else:  # palette
            row = []
            for v in line[:width]:
                a = trns[v] if trns and v < len(trns) else 255
                row.append((plte[v * 3], plte[v * 3 + 1], plte[v * 3 + 2], a))
            out.append(row)
    return width, height, out


def write_png(path, width, height, pixels, alpha=True):
    """Write rows of (r, g, b, a) as PNG. alpha=False writes opaque RGB (required for App Store icons)."""
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    raw = bytearray()
    for row in pixels:
        raw.append(0)
        if alpha:
            for px in row:
                raw.extend(px)
        else:
            for r, g, b, _a in row:
                raw.extend((r, g, b))
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n")
        fh.write(chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6 if alpha else 2, 0, 0, 0)))
        fh.write(chunk(b"IDAT", zlib.compress(bytes(raw), 6)))
        fh.write(chunk(b"IEND", b""))


def flatten(pixels, bg=(255, 255, 255)):
    """Composite RGBA rows over a solid colour."""
    out = []
    for row in pixels:
        new = []
        for r, g, b, a in row:
            if a == 255:
                new.append((r, g, b, 255))
            else:
                t = a / 255.0
                new.append((round(r * t + bg[0] * (1 - t)), round(g * t + bg[1] * (1 - t)),
                            round(b * t + bg[2] * (1 - t)), 255))
        out.append(new)
    return out


def downscale(width, height, pixels, size):
    """Box-filter a square-ish image down to size×size (used for analysis, not for deliverables)."""
    if width == size and height == size:
        return pixels
    out = []
    for y in range(size):
        y0, y1 = y * height // size, max((y + 1) * height // size, y * height // size + 1)
        row = []
        for x in range(size):
            x0, x1 = x * width // size, max((x + 1) * width // size, x * width // size + 1)
            r = g = b = a = n = 0
            for yy in range(y0, y1):
                src = pixels[yy]
                for xx in range(x0, x1):
                    pr, pg, pb, pa = src[xx]
                    r += pr; g += pg; b += pb; a += pa; n += 1
            row.append((r // n, g // n, b // n, a // n))
        out.append(row)
    return out


def load_small(path, size=128):
    """Read an icon PNG and return it downscaled to size×size RGBA rows. Non-PNG inputs are converted with sips."""
    if not path.lower().endswith(".png"):
        path = convert_to_png(path)
    w, h, px = read_png(path)
    return downscale(w, h, px, size)


def convert_to_png(path):
    import shutil
    import subprocess
    import tempfile
    out = os.path.join(tempfile.mkdtemp(prefix="icon-"), "converted.png")
    if shutil.which("sips"):
        subprocess.run(["sips", "-s", "format", "png", path, "--out", out], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=False)
    if not os.path.exists(out):
        raise ValueError(f"{path}: only PNG input is supported here (convert it to PNG first)")
    return out


# ----------------------------------------------------------------------------- colour

def _lin(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def oklab(rgb):
    r, g, b = _lin(rgb[0]), _lin(rgb[1]), _lin(rgb[2])
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def lch(rgb):
    L, a, b = oklab(rgb)
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def delta(lab1, lab2):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(lab1, lab2)))


def luminance(rgb):
    return 0.2126 * _lin(rgb[0]) + 0.7152 * _lin(rgb[1]) + 0.0722 * _lin(rgb[2])


def contrast(rgb1, rgb2):
    a, b = sorted((luminance(rgb1), luminance(rgb2)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def hexcolor(rgb):
    return "#%02X%02X%02X" % tuple(int(round(v)) for v in rgb[:3])


def hue_name(rgb):
    """Coarse colour family used for category statistics."""
    L, C, H = lch(rgb)
    if C < 0.035:
        return "black" if L < 0.30 else "white" if L > 0.90 else "grey"
    if L < 0.22:
        return "black"
    for limit, name in ((20, "red"), (50, "red"), (75, "orange"), (108, "yellow"), (165, "green"), (215, "teal"),
                        (275, "blue"), (318, "purple"), (350, "pink"), (361, "red")):
        if H < limit:
            if name in ("orange", "yellow") and L < 0.50:
                return "brown"
            return name
    return "red"


# ----------------------------------------------------------------------------- analysis

def mean_rgb(pixels_iter):
    r = g = b = n = 0
    for pr, pg, pb in pixels_iter:
        r += pr; g += pg; b += pb; n += 1
    return (r / n, g / n, b / n) if n else (0, 0, 0)


def ground_model(px):
    """Estimate the icon's ground (background) at every pixel from its border ring.

    Works for flat grounds and for smooth gradients: each pixel's ground colour is interpolated from the four
    nearest edge samples (a Coons-style blend). Returns (function(x, y) -> lab, ring_rgb_list).
    """
    n = len(px)
    inset = max(1, n // 40)  # stay just inside the edge to avoid antialiasing
    top = [px[inset][x][:3] for x in range(n)]
    bottom = [px[n - 1 - inset][x][:3] for x in range(n)]
    left = [px[y][inset][:3] for y in range(n)]
    right = [px[y][n - 1 - inset][:3] for y in range(n)]

    def smooth(line):
        k = max(2, n // 16)
        out = []
        for i in range(n):
            seg = line[max(0, i - k):i + k + 1]
            seg = sorted(seg, key=lambda c: c[0] + c[1] + c[2])
            out.append(seg[len(seg) // 2])  # median resists glyphs that touch the edge
        return out

    top, bottom, left, right = smooth(top), smooth(bottom), smooth(left), smooth(right)
    lt, lb, ll, lr = ([oklab(c) for c in line] for line in (top, bottom, left, right))

    def at(x, y):
        u, v = x / (n - 1), y / (n - 1)
        wx, wy = min(u, 1 - u), min(v, 1 - v)
        horiz = tuple(ll[y][i] * (1 - u) + lr[y][i] * u for i in range(3))
        vert = tuple(lt[x][i] * (1 - v) + lb[x][i] * v for i in range(3))
        # weight towards the nearer pair of edges
        a = (wy + 1e-6) / (wx + wy + 2e-6)
        return tuple(horiz[i] * a + vert[i] * (1 - a) for i in range(3))

    return at, top + bottom + left + right


def analyze(px, threshold=0.075):
    """Separate glyph from ground and measure the things that decide whether an icon reads.

    px: square RGBA rows (128 px is plenty). Returns a dict of plain numbers and colours.
    """
    n = len(px)
    ground_at, ring = ground_model(px)
    mask = [[False] * n for _ in range(n)]
    fg, bg = [], []
    transparent = 0
    for y in range(n):
        row = px[y]
        for x in range(n):
            r, g, b, a = row[x]
            if a < 250:
                transparent += 1
            if delta(oklab((r, g, b)), ground_at(x, y)) > threshold:
                mask[y][x] = True
                fg.append((r, g, b))
            else:
                bg.append((r, g, b))
    area = n * n
    cover = len(fg) / area
    xs = [x for y in range(n) for x in range(n) if mask[y][x]]
    ys = [y for y in range(n) for x in range(n) if mask[y][x]]
    if xs:
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        bbox = (x0 / n, y0 / n, (x1 + 1) / n, (y1 + 1) / n)
        cx, cy = sum(xs) / len(xs) / n, sum(ys) / len(ys) / n
    else:
        bbox, cx, cy = (0.5, 0.5, 0.5, 0.5), 0.5, 0.5
    # how much glyph touches the outer 2 % frame (elements bleeding off the canvas)
    edge = max(1, n // 50)
    edge_px = edge_fg = 0
    for y in range(n):
        for x in range(n):
            if x < edge or y < edge or x >= n - edge or y >= n - edge:
                edge_px += 1
                edge_fg += mask[y][x]
    # thin detail: glyph area that disappears under a morphological opening of ~1.6 % of the canvas
    rad = max(1, round(n * 0.016))
    eroded = _erode(mask, rad)
    opened = _dilate(eroded, rad)
    kept = sum(sum(r) for r in opened)
    thin = 1 - kept / len(fg) if fg else 0.0

    ring_rgb = mean_rgb(ring)
    ring_l = [oklab(c)[0] for c in ring]
    fg_rgb = mean_rgb(fg) if fg else ring_rgb
    bg_rgb = mean_rgb(bg) if bg else ring_rgb
    fg_l = [oklab(c)[0] for c in fg[::max(1, len(fg) // 4000)]] if fg else [0]
    mean_fl = sum(fg_l) / len(fg_l)
    return {
        "transparent_ratio": transparent / area,
        "ground": hexcolor(ring_rgb),
        "ground_family": hue_name(ring_rgb),
        "ground_lightness": round(oklab(ring_rgb)[0], 3),
        "ground_chroma": round(lch(ring_rgb)[1], 3),
        "ground_gradient": round(max(ring_l) - min(ring_l), 3),
        "glyph": hexcolor(fg_rgb),
        "glyph_family": hue_name(fg_rgb),
        "glyph_coverage": round(cover, 3),
        "glyph_bbox": tuple(round(v, 3) for v in bbox),
        "glyph_width": round(bbox[2] - bbox[0], 3),
        "glyph_height": round(bbox[3] - bbox[1], 3),
        "glyph_centre": (round(cx, 3), round(cy, 3)),
        "glyph_shading": round(math.sqrt(sum((v - mean_fl) ** 2 for v in fg_l) / len(fg_l)), 3),
        "edge_touch": round(edge_fg / edge_px, 3),
        "thin_detail": round(thin, 3),
        "contrast": round(contrast(fg_rgb, bg_rgb), 2),
        "lightness_gap": round(abs(oklab(fg_rgb)[0] - oklab(bg_rgb)[0]), 3),
        "palette": palette(px),
    }


def _erode(mask, r):
    n = len(mask)
    tmp = [[all(mask[y][xx] for xx in range(max(0, x - r), min(n, x + r + 1))) for x in range(n)] for y in range(n)]
    return [[all(tmp[yy][x] for yy in range(max(0, y - r), min(n, y + r + 1))) for x in range(n)] for y in range(n)]


def _dilate(mask, r):
    n = len(mask)
    tmp = [[any(mask[y][xx] for xx in range(max(0, x - r), min(n, x + r + 1))) for x in range(n)] for y in range(n)]
    return [[any(tmp[yy][x] for yy in range(max(0, y - r), min(n, y + r + 1))) for x in range(n)] for y in range(n)]


def palette(px, k=5):
    """Dominant colours as [(hex, share)], by coarse quantisation then merging near neighbours."""
    counts = {}
    total = 0
    for row in px:
        for r, g, b, a in row:
            if a < 128:
                continue
            key = (r >> 4, g >> 4, b >> 4)
            c = counts.get(key)
            if c is None:
                counts[key] = [1, r, g, b]
            else:
                c[0] += 1; c[1] += r; c[2] += g; c[3] += b
            total += 1
    cells = sorted(counts.values(), key=lambda c: -c[0])[:64]
    groups = []
    for n, r, g, b in cells:
        rgb = (r / n, g / n, b / n)
        lab = oklab(rgb)
        for grp in groups:
            if delta(lab, grp["lab"]) < 0.09:
                w = grp["n"] + n
                grp["rgb"] = tuple((grp["rgb"][i] * grp["n"] + rgb[i] * n) / w for i in range(3))
                grp["n"] = w
                break
        else:
            groups.append({"n": n, "rgb": rgb, "lab": lab})
    groups.sort(key=lambda g_: -g_["n"])
    return [(hexcolor(g_["rgb"]), round(g_["n"] / total, 3)) for g_ in groups[:k] if g_["n"] / total >= 0.02]


def signature(px, grid=8):
    """A grid×grid OKLab thumbnail used to find look-alikes."""
    n = len(px)
    sig = []
    for gy in range(grid):
        for gx in range(grid):
            cell = [px[y][x][:3] for y in range(gy * n // grid, (gy + 1) * n // grid)
                    for x in range(gx * n // grid, (gx + 1) * n // grid)]
            sig.append(oklab(mean_rgb(cell)))
    return sig


def signature_distance(a, b):
    return sum(delta(x, y) for x, y in zip(a, b)) / len(a)


# ----------------------------------------------------------------------------- html

# Apple's icon shape is a continuous-curvature "squircle", not a plain rounded rectangle. This path is the usual
# superellipse approximation (exponent 5) on a 100×100 box; it is close enough for previews. Never bake it into deliverables:
# the system applies its own mask.
def _superellipse(n=5.0, steps=96):
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        c, s_ = math.cos(t), math.sin(t)
        x = 50 + 50 * (abs(c) ** (2 / n)) * (1 if c >= 0 else -1)
        y = 50 + 50 * (abs(s_) ** (2 / n)) * (1 if s_ >= 0 else -1)
        pts.append(f"{x:.2f} {y:.2f}")
    return "M" + "L".join(pts) + "Z"


SQUIRCLE_PATH = _superellipse()


def esc(text):
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))

# SVG materials: tested recipes for light and depth

All snippets render correctly in librsvg (`rsvg-convert`) and Chromium. They assume a `viewBox="0 0 1024 1024"`.
cairosvg and macOS Quick Look ignore most filters: do not judge shadows or glows with them.

Rules for every recipe:

- Gradients carry light; filters carry softness (shadow, glow, blur). Use the fewest that do the job.
- Give each filter a generous region (`x="-30%" y="-30%" width="160%" height="170%"`) or the blur is clipped square.
- Use `gradientUnits="userSpaceOnUse"` when several shapes must share one continuous light.
- Unique ids per file. Keep layers in `<g id="background">`, `<g id="midground">`, `<g id="foreground">`.
- No `<text>`, no `<image>`, no external references in a master.

## 1. Grounds

**Dark stage** (the benchmark default for media, pro tools, night apps). Lighter and slightly coloured where the light
falls, near-black at the corners. Tint it toward the mark's hue (warm black under gold, blue-black under cyan).

```xml
<radialGradient id="bg" cx="50%" cy="38%" r="80%">
  <stop offset="0"  stop-color="#2A2F3A"/>
  <stop offset=".6" stop-color="#14171D"/>
  <stop offset="1"  stop-color="#08090B"/>
</radialGradient>
<rect width="1024" height="1024" fill="url(#bg)"/>
```

**Saturated ground with top light.** A vertical gradient of one hue (about 10–15 % lightness change), plus a soft
white light from the top edge.

```xml
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#3D8BFF"/><stop offset="1" stop-color="#1557E0"/>
</linearGradient>
<radialGradient id="toplight" cx="50%" cy="0%" r="90%">
  <stop offset="0" stop-color="#fff" stop-opacity=".28"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
</radialGradient>
<rect width="1024" height="1024" fill="url(#bg)"/>
<rect width="1024" height="1024" fill="url(#toplight)"/>
```

**Light ground.** White to a cool or warm off-white (`#FFFFFF` → `#E9ECF2`). Light grounds need a mark with strong
colour and a visible shadow, or the tile disappears on light wallpapers.

Avoid: a hotspot directly behind a dark mark (the mark becomes a hole); gradients between two different hues unless
that is the idea; mid-grey or mid-brown grounds.

## 2. Shadows

**Contact shadow under the mark** on a dark ground (black, strong, short):

```xml
<filter id="shadow" x="-30%" y="-30%" width="160%" height="170%">
  <feDropShadow dx="0" dy="24" stdDeviation="24" flood-color="#000" flood-opacity=".55"/>
</filter>
<g filter="url(#shadow)"> …the whole mark… </g>
```

On a coloured or light ground, **tint the shadow with a darker shade of the ground** and lower the opacity
(`flood-color="#0A2A6E" flood-opacity=".4"` on blue; `#7A4300` at `.35` on amber). Black shadows on colour look dirty.

Apply the filter once, to the group, not to each part, or the parts shadow each other.

## 3. Glow

Light spilling from the mark onto a dark ground. Draw a blurred ellipse of the mark's hue *behind* the mark, low
opacity. Keep it subtle: at more than about 0.25 opacity it turns to fog and muddies the ground.

```xml
<filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="46"/></filter>
<ellipse cx="512" cy="560" rx="300" ry="200" fill="#FF6A1F" opacity=".2" filter="url(#glow)"/>
```

## 4. Fold (ribbon)

The mark is a band that turns back on itself. Draw the whole silhouette in the lit colour, then draw the turned part
on top in a darker, slightly more saturated shade of the same hue. The fold line is a straight edge; the shade is
darkest at the fold.

```xml
<linearGradient id="lit"  x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FF7A2E"/><stop offset="1" stop-color="#FF5A1F"/></linearGradient>
<linearGradient id="turn" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#C93A0A"/><stop offset="1" stop-color="#E24A12"/></linearGradient>
<g filter="url(#shadow)">
  <path d="M330 250 H470 L694 512 L470 774 H330 L554 512 Z" fill="url(#lit)"/>
  <path d="M330 250 H470 L582 381 L512 463 Z" fill="url(#turn)"/>
</g>
```

## 5. Facets (carved or gem-cut marks)

Split each stroke of the mark along its centre line into two faces and give every face a value from its orientation.
With the light at upper left, `L = (-0.6, -0.8)`, a face whose outward normal is `n` gets brightness `n · L`:

| n · L | Role | Gold example |
|---|---|---|
| ≈ +0.9 | brightest face | `#FFF4C8` → `#FBDD8A` |
| ≈ +0.6 | lit | `#FCE3A0` → `#F0C566` |
| ≈ +0.2 | half-lit | `#EDC56C` → `#DBA848` |
| ≈ −0.2 | half-shade | `#CB963A` → `#AE7825` |
| ≈ −0.6 | shade | `#A9772B` → `#8A5C1B` |
| ≈ −0.9 | deepest shade | `#875918` → `#6A430F` |

Each face also gets a slight top-to-bottom gradient (the two colours in the table) from one shared
`userSpaceOnUse` gradient span, so the faces agree about where the light is. Where two strokes join, the boundary
between faces runs along the line from the concave corner to the point where the two centre lines meet; compute it,
do not guess. Adjacent faces must differ by a clear step. Under the facets, draw the full silhouette once in a
mid tone so antialiasing seams between faces do not show the ground.

For any other hue, build the same six-step ramp by keeping hue fixed and moving lightness and chroma together.

## 6. Volume with inner highlight

A smooth object: vertical gradient, a soft light edge on the top inside, a tinted shadow below.

```xml
<linearGradient id="body" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#CFE0FF"/></linearGradient>
<filter id="inner" x="-10%" y="-10%" width="120%" height="120%">
  <feOffset in="SourceAlpha" dx="0" dy="10" result="off"/>
  <feComposite in="SourceAlpha" in2="off" operator="out" result="edge"/>
  <feGaussianBlur in="edge" stdDeviation="5" result="blur"/>
  <feFlood flood-color="#fff" flood-opacity=".7"/><feComposite in2="blur" operator="in" result="hl"/>
  <feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="hl"/></feMerge>
</filter>
<g filter="url(#shadow)"><rect x="232" y="292" width="560" height="440" rx="120" fill="url(#body)" filter="url(#inner)"/></g>
```

Flip `dy` to a negative value and the flood to a dark colour for an inner shadow at the bottom edge.

## 7. Layers

Two or three flat or gently graded shapes, each with its own soft shadow onto the one below. Offset them along one
diagonal; keep corner radii related (same radius, or radius scaled with size). The front layer is the lightest and
most saturated.

```xml
<g filter="url(#softshadow)"><rect x="262" y="250" width="420" height="420" rx="96" fill="#0E3B2E"/></g>
<g filter="url(#softshadow)"><rect x="342" y="354" width="420" height="420" rx="96" fill="url(#front)" filter="url(#inner)"/></g>
```

On tvOS these become real parallax layers, so put each in its own layer group.

## 8. Glass and gloss

A translucent pane: fill `#FFFFFF` at 0.12–0.2 opacity, a 1.5–2.5 % wide inner highlight on the top edge (recipe 6),
and a blurred copy of what is behind it if you need frosted glass (`feGaussianBlur` on a duplicate of the lower
layer, clipped to the pane). Use it only when glass is the idea. Do not paint a fake glossy arc across the top half of
the tile: the system adds its own highlights and the 2008 look is instantly dated. On iOS 26 and later, the real
Liquid Glass treatment is applied by the system from layered artwork (see `platforms.md`).

## 9. Rounded shapes that stay sharp

For a play triangle or any polygon with soft corners, draw the polygon and add a same-colour stroke with
`stroke-linejoin="round"`; the stroke width is twice the corner radius. Remember the shape grows by half the stroke.

```xml
<path d="M452 412 V612 L632 512 Z" fill="#1557E0" stroke="#1557E0" stroke-width="36" stroke-linejoin="round"/>
```

## 10. The generator pattern

Typing coordinates by hand produces near-misses. For anything beyond three or four shapes, write a short script that
computes every point from named parameters and writes the SVG. A refinement then becomes a number change, and
variants (colourways, weights) are loops.

```python
def wedge_m(x0=166, y0=252, W=692, H=520, leg=164, foot=268, notch=0.60, crotch=0.83):
    """Two mirrored wedges forming a heavy M. Returns (left, right) point lists."""
    y1, ya, yb = y0 + H, y0 + H * notch, y0 + H * crotch
    left = [(x0, y0), (x0 + leg, y0), (512, ya), (512, yb), (x0 + foot, y1), (x0, y1)]
    return left, [(1024 - x, y) for x, y in left]

pts = lambda p: " ".join(f"{x:.1f},{y:.1f}" for x, y in p)
left, right = wedge_m()
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">
<defs>…</defs>
<g id="background"><rect width="1024" height="1024" fill="url(#bg)"/></g>
<g id="foreground"><g filter="url(#shadow)">
  <polygon points="{pts(right)}" fill="url(#shade)"/><polygon points="{pts(left)}" fill="url(#lit)"/>
</g></g></svg>'''
open("concept.svg", "w").write(svg)
```

Keep the generator beside the SVG it produced; it is the real source file.

## 11. Before calling a file finished

- First painted element is a full-canvas, square-cornered, opaque rect.
- One shadow filter on the mark group; at most one glow; at most one highlight device.
- No stroke under 2.5 % of the canvas; no low-opacity outline decoration.
- Layer groups present if tvOS, Android or Icon Composer output is wanted.
- `icon_audit.py` is clean, and you have looked at the render.

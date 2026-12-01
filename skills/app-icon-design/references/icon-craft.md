# Icon craft: what "premium" consists of

"Make it look professional" is not actionable. This file breaks the quality of top icons into decisions you can make
and check.

## 1. An icon is an object, a logo is a signature

A logo must survive one-colour printing, embroidery and a fax. An app icon never leaves a backlit screen, always has
its own tile, and is always small. So the rules differ:

| | Logo | App icon |
|---|---|---|
| Ground | none (works on anything) | part of the design, always present |
| Colour and gradients | minimal, must work in one colour | full colour; light and depth are expected |
| Shape | free | fixed tile, mask applied by the system |
| Text | often a wordmark | almost never |
| Judged | alone, large and small | between other icons, small |

Placing a logo on a coloured square gives the "logo on a tile" look: correct, flat, forgettable. Designing an icon
means deciding **ground, mark and light together**, as one small scene.

## 2. Anatomy

**Ground.** The full-bleed background. It sets the colour the app owns on the shelf. A designed ground is never one
flat fill by default: it is a slow gradient or a vignette that agrees with the light (lighter where light falls,
typically upper centre; darker at the bottom corners). The change is subtle: a lightness range of 0.04–0.15 in OKLab
terms is typical. On a black ground this is the difference between "void" and "stage".

**Mark.** The one subject. It needs:

- *Mass.* It spans 55–80 % of the canvas width (the audit reports this) and covers roughly 15–40 % of the area. Timid
  marks are the most common reason an icon looks like a draft.
- *A silhouette.* Fill the mark with one flat colour in your head: is it still recognisable and distinctive? If the
  idea lives in interior detail, it dies at 60 pt.
- *Weight.* No part thinner than 2.5 % of the canvas (about 26 px on 1024). Thin strokes read as wireframes.
- *An ownable twist.* The thing in the drawing that a competitor's icon does not have: a fold, a cut, an unusual
  proportion, a second reading. A plain letter in a geometric sans has none.

**Light.** One direction for the whole icon (upper left or top is conventional). It shows up as: the ground's
gradient, value differences between the mark's faces, one shadow under the mark, and at most one highlight. Light is
what makes an icon read as an object. It is also what gets overdone: if you can count more than three light effects,
remove some.

## 3. Kinds of idea, with their traps

| Kind | Works when | Trap |
|---|---|---|
| **Letterform** (initial as object) | The name is the brand; the letter gets a real form idea (fold, facet, cut, ligature) | A stock-font initial on a tile. Also: carries no category cue, which matters for unknown apps |
| **Object** (one thing from the product's world) | The object is specific and drawn with character | The category's clip-art object (TV, camera, envelope) that every competitor already uses |
| **Metaphor** (a thing standing for the benefit) | The benefit is clearer than the function | Needs explaining; metaphors that fit any app (rockets, lightning) |
| **Abstract** (shape with no referent) | Strong colour and form can carry recognition | Looks like a generic gradient blob; says nothing |
| **Hybrid** (letter that is also an object) | The two readings share geometry honestly | Forcing it: a letter that no longer reads, or an object that needs a caption |

Do not default to the initial. A letter is the weakest starting point for an unknown app: it carries no meaning, and
the usual repair, attaching a category prop to it (a film-strip M, a letter studded with marquee bulbs, a letter
under a projector beam), produces the most recognisable kind of amateur icon. None of the benchmarks explains its
category with a prop. If a letter is used, its whole value must come from one form idea and the finish; if a
category cue is wanted, it must be the geometry of the mark itself, with nothing attached.

## 4. Colour

- **One hero hue.** Plus black, white or one neutral. A second hue only when it is the idea.
- **Extremes read best.** Grounds that are truly dark (OKLab L below 0.25), truly light (above 0.9) or strongly
  saturated. Mid-light, low-chroma grounds look muddy beside real icons; the audit flags them.
- **Metallic gradients are the stock look.** A gold, chrome or glass gradient on a dark ground is what templates
  and image models produce by default, and reviewers name it as the giveaway every time. The benchmarks use flat or
  nearly flat saturated colour (a red, a blue) and get depth from one fold or shadow. Treat gold as a *colour*
  (a flat amber-yellow), not as a *metal*, unless a flat version has already lost on the peer sheet.
- **Gold, bronze and brown are hard.** Yellow darkens into olive and mud. Keep golds between roughly `#FFE9A8`
  (highlight), `#F2B93F` (body) and `#8F5E14` (shade), and never let the shade drift green. Dark-on-yellow marks
  need near-black darks (below `#2A1F12`), not mid-browns.
- **Contrast.** Mark against ground at 3:1 or more; most benchmarks sit between 3:1 and 12:1.
- **Check the shelf.** If the hue matches most competitors', it is camouflage however good the drawing is.

## 5. Depth: pick one device and commit

Top icons almost always use exactly one way of making the mark dimensional:

| Device | What it is | Suits |
|---|---|---|
| **Fold** | The mark is a ribbon or sheet that turns; the turned part is darker | Letterforms, arrows, play shapes |
| **Facet** | The mark is cut like a gem or carved letter; faces take different values from one light | Letters, crystals, bold geometric marks |
| **Layer** | Two or three flat shapes stacked with soft shadows between them | Objects, cards, anything with parts |
| **Volume** | One smooth form shaded with a gradient, a soft highlight, a contact shadow | Spheres, pills, friendly objects |
| **Glow** | The mark emits light onto a dark ground | Media, night, energy; use sparingly |
| **Flat** | No depth at all | Only with a superb silhouette and colour; compare on the peer sheet |

Mixing devices (a bevelled, glowing, layered, glossy mark) is the amateur signature. Recipes for each are in
`svg-materials.md`.

Value steps between faces must be clearly separate. For a faceted mark, assign each face a brightness from its
orientation to the light (a dot product is enough) and spread the values across the full range from highlight to
shade. Faces that differ by only a few percent read as dirt, not as form.

## 6. Proportion and optical adjustments

- Draw on the 1024 grid; place the mark's visual centre slightly above the geometric centre (10–20 px) because the
  eye reads true centre as low.
- A play triangle or any shape heavier on one side is centred by its centroid, not its bounding box.
- Keep 8–10 % clear margin unless the artwork deliberately bleeds off the tile. Half-bleeds read as cropping errors.
- Pointed and round forms overshoot flat ones slightly (1–2 %) to look the same size.
- The system mask cuts the corners: keep everything that matters inside the central 80 %.
- For tvOS, the icon is 5:3 and layered. Design the mark so it also sits well in a wide frame (see `platforms.md`).

## 7. Small size

At 60 pt (120–180 device pixels) the icon is judged; at 29–40 pt (Settings, Spotlight, notifications) it must still be
identifiable. Therefore:

- The idea must be in the silhouette and the two or three largest value areas.
- Gaps and counters need to stay open: nothing narrower than about 3 % of the canvas.
- Interior detail (thin highlights, textures, small secondary shapes) should be either absent or irrelevant to the read.
- Look at the ladder on `home.png` every round. If the 29 px version is a blob, simplify the master; do not rely on
  a separate small version, since modern platforms take one image.

## 8. Subtraction

Top icons are the result of removing things. Count the separate shapes in the mark: Netflix has three, YouTube two,
most benchmarks under five. If yours has twenty (rows of holes, dots, rays), the count itself is the problem. Take
the element away, render again, and compare on the peer sheet; the simpler version almost always sits better.

# Image-model candidates

An image model draws what code-built SVG cannot: soft volume, convincing material, subtle light. It also produces
its own kind of failure (busy detail, fake depth everywhere, baked tile corners, near-copies of famous icons). Treat
its output as candidates that face the same sheets and the same blind gate as everything else.

## 1. Two ways to use it

**Exploration by volume (default).** An image model is good at inventing form and bad at being told exactly what
to draw. So let it originate: write eight to twelve different prompts (different subject, material and colour
treatment each), generate three or four variants of each *without* `--ref`, and put all 30 to 40 results on one
sheet for the user to pick from by eye:

```bash
python3 scripts/icon_lineup.py icon-work/gen/*.png --competitors icon-work/research/competitors.json \
    --only explore --out-dir icon-work/gen/lineup
```

Show `explore.png` to the user and ask for the numbers worth pursuing. Volume plus a human eye is how these models
give good results; two hand-picked candidates is not. Check `--credits` first and say what the run will cost.

**Refinement.** For a picked image: regenerate with it as `--ref` and a one-line correction, in a few variants.

**Do not feed your own SVG silhouette as `--ref` to get a "finished" version.** It ties the model to the weakest
part of the pipeline (code-drawn geometry) and returns the same shape with a stock bevel. Use an SVG as reference
only when the user has already approved that exact shape.

The category study comes first either way: prompts describe concepts with a reason, in the surface and colour the
analysis calls for. "An app icon for a video app" gives the category average.

## 2. Writing the prompt

Name, in this order: **subject** (one object or form, described geometrically), **ground** (colour with hex, how the
light falls on it), **material and finish** (matte enamel, brushed metal, frosted glass, folded paper), **light**
(one direction), **palette** (hex values, "only these colours"), **what to leave out**.

> A single bold ribbon folded once into a forward-leaning chevron, seen straight on. Ground: warm near-black
> #0E0B08 with a faint lighter pool at upper centre. Ribbon: satin gold, body #F2B93F, highlight #FFE9A8, the folded
> part in shade #8F5E14. One soft contact shadow under the form. Only black and gold. No other objects.

Rules that prevent the usual failures:

- One subject. If the sentence contains "and" between two objects, it is two icons.
- Give hex colours; models drift toward orange-teal and purple-blue defaults.
- Say what the form is *not* allowed to carry: no film strips, bulbs, antennas, sparkles, lens flares, stars.
- Do not name other brands or apps in the prompt, and do not pass competitors' icons as `--ref`. That asks for a copy.
- `--ref` is for the user's own material (the current icon, a sketch) or a generated image being refined.
- Vary the surface across prompts: flat matte colour, soft volume, folded paper, glass. Do not let every prompt
  default to metal on black.
- The script appends the technical requirements (full-bleed square, no rounded corners, no text, no mockup).

## 3. Models

`--model nano-banana-pro` (default) follows detailed prompts and references well. `gpt-image` is the alternative
with the strongest prompt adherence and clean graphic output; `seedream` and `ideogram` are cheap ways to get more
variety. If a result set is weak, change the concept or the prompt before changing the model.

## 4. Choosing

Open every image at full size, then on `home.png`. Reject without discussion:

- a tile drawn inside the canvas (rounded corners, border, shadow around it): the audit's baked-corner check flags it;
- any text, pseudo-letters, watermark;
- more than one subject, or fine detail that turns to noise at 60 pt;
- anything the look-alike check or your own eye places near a real icon.

Small defects (a stray speck, slightly off-centre mark) are fixed by regenerating with the image as `--ref` and a
one-line correction, not by accepting them.

## 5. From raster to a production master

A 1024 px opaque PNG is all the App Store and Xcode require for iOS, so a raster master is legitimate. Generate the
final at `--resolution 4K` (or regenerate the chosen image as `--ref` at 4K) so every exported size is a downscale.
`export_app_icons.py` accepts the PNG directly.

What a flat raster does not give you, and how to get it:

| Need | Route |
|---|---|
| tvOS parallax layers, Icon Composer layers | Regenerate two images from the chosen one as `--ref`: "the same background only, subject removed" and "the same subject only on a plain contrasting ground" (use `gpt-image` or `seedream` with `--input-json '{"background":"transparent"}'` for the subject). Check that they recompose to the original. |
| Dark and tinted iOS variants | Regenerate from the reference: same mark on a darker ground; and a greyscale light-on-black version. |
| A true vector master | Rebuild it in SVG with the raster open beside it, using the generator pattern from step 4. This works when the mark is simple, which a good icon is. Put the rebuild on the peer sheet next to the raster: if the rebuild loses what made the raster good (usually the material), ship the raster and keep the SVG for the monochrome and tinted variants. |

Automatic tracers (potrace, vtracer) give usable results only for flat two- or three-colour marks; on shaded
artwork they produce hundreds of blobs. Do not ship traced output unseen.

## 6. Honesty

- Say which candidates came from an image model and which model.
- The reference files and the prompt are sent to kie.ai; do not put private information in the prompt.
- Generated artwork can resemble existing marks. Recommend a trademark and reverse-image check before launch.

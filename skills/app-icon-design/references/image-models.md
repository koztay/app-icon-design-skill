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

## 1b. Cost

Resolution and quality drive the price far more than the choice of provider. Exploration and refinement run as
drafts (the default: 1K, medium quality); a 1K draft is already larger than any size it is judged at. Use `--final`
(4K, high) once, for the icon the user chose. Before a run of more than ten images, generate one, read the
"per image" figure the script prints, multiply, and tell the user the expected cost. Report the total afterwards.

## 2. Writing the prompt

**Short, physical, and not about icons.** Describe a real object made of a real material, as if briefing a product
photographer, in one or two sentences:

> An origami letter M folded from amber-yellow paper, studio photograph, on a near-black backdrop.

That is the whole prompt. A single sentence like this beats a paragraph of specifications, because the model then
renders an object with real light, real texture and real construction logic (where the paper folds, where it casts
shadow). The long form fails in a specific way: words such as "app icon", "logo", "vector", "flat", "clean",
"minimal", lists of hex values and lists of prohibitions pull the result toward stock clip art.

- Name a **craft or material** that implies its own form: origami, folded card, cast glass, turned wood, bent
  steel strip, neon tube, moulded rubber, cut felt. The material is where the ownable twist comes from.
- Name the **subject** plainly (a letter, a play triangle, a screen). One subject.
- Name the **two colours** in words, plus at most one hex for the brand colour.
- Leave framing to the script's short suffix. Do not add negative lists; if a result has a defect, regenerate.
- Do not name other brands or pass competitors' icons as `--ref`. `--ref` is for the user's own material (the
  current icon, a sketch, an image the user made elsewhere and likes) or a generated image being refined.
- Vary material across prompts rather than adjectives.

If the user shows an image they like from any other tool, that is the best reference there is: pass it with
`--ref` and ask only for what must change (colour, backdrop, square framing).

## 3. Models

Run the same short prompts through **both** `--model gpt-image` and `--model nano-banana-pro`: they differ more
than variants of one model do, and which one wins depends on the material. In practice `gpt-image` (the default)
tends to fill the frame with one bold object on a plain backdrop, which is what an icon needs; `nano-banana-pro`
tends to photograph a smaller object in a scene with a floor and falloff, which then needs reframing. `seedream` and `ideogram` are cheap
extra variety. If a result set is weak, shorten the prompt and change the material before anything else.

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
final with `--final` (regenerate the chosen image as `--ref`) so every exported size is a downscale.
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

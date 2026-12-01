---
name: app-icon-design
description: Designs App Store-quality app icons by studying the app and its category first. Scans the project folder (current icon, brand colours, screenshots, store listing), downloads the real icons of direct competitors and of the category's best-designed apps, analyses that standard, designs layered SVG icons with real light and depth, judges them beside the real icons at Home Screen size with a blind review, and exports iOS, iPadOS, tvOS, macOS, Android and web icon sets. Use whenever the user wants an app icon, App Store icon, launcher or Home Screen icon, tvOS or Android adaptive icon, or a "logo" for an app designed, redesigned, refreshed, critiqued or compared with competitors; when an icon looks amateur, generic or AI-made and should reach the level of the category's top apps; or when they point at an app's code, screenshots or store page and ask for an icon that fits. For company logos with wordmarks, lockups and brand guidelines, use the logo-design skill.
---

# App Icon Design

An app icon is not a logo placed on a square. It is a small, lit object that has to win a glance at 60 pt between
other apps, on a shelf where the neighbours are Netflix and the direct competitors alike. People judge the whole app
by it before they have read a word.

Two things decide whether the result is good, and both are easy to skip:

1. **Looking at the category before drawing.** The standard is defined by real icons, not by taste. Fetch them, look at
   them, write down what they do.
2. **Looking at your own work the way a stranger will.** At true size, between those real icons, without your intent
   in your head. An icon that seems fine alone at 1024 px routinely looks like a draft on the shelf.

Everything below serves those two acts. Reply in the user's language.

## Workflow

Work in a folder such as `icon-work/` next to (not inside) the app's source. Scripts live in `scripts/` beside this
file (`${CLAUDE_SKILL_DIR}/scripts/` in Claude Code); run them with `python3 <skill-dir>/scripts/<name>.py`. They need
only Python 3.9+ and an SVG renderer: `rsvg-convert` (librsvg) is the best choice, a Chromium-based browser also
works. Check with `python3 scripts/render_png.py --which`; if only `cairosvg` or `qlmanage` is listed, shadows and
glows will not render, so install librsvg first (`brew install librsvg`, `apt install librsvg2-bin`).

### 1. Learn the app

```bash
python3 scripts/app_scan.py <project-folder> --out icon-work            # add --lookup if the app is on the App Store
```

Read `icon-work/app-profile.md`, then **open the current icon and three to five screenshots and look at them**. The
scan finds the name, platforms, current icon, brand colours from asset catalogs and theme files, fonts, store text and
screenshots. Anything the user handed you (references, an old icon, a brief) outranks what the scan infers.

If there is no project folder, get the same facts from the user or the store page: what the app does, who uses it,
which platforms, existing colours, and what the current icon is.

Settle these before moving on, asking only what you could not find (one short message, or `AskUserQuestion`):

- **What the app is in five words**, and the one feeling it should give.
- **Equity**: what in the current icon do existing users recognise? Usually it is the colour. An initial letter is
  not equity unless the user says so: ask before treating it as fixed, and never let it decide the concepts.
- **Platforms**: iOS only, or also tvOS (wide, layered), macOS, Android (adaptive)? This changes how the master is built.

### 2. Study the category

```bash
python3 scripts/fetch_store_icons.py --out icon-work/research \
    --term "<what users type to find this app>" --term "<second phrasing>" \
    --name "<category leader>" --name "<another>" ... \
    --chart <genre>                                    # optional: the category's top chart
```

- `--term` gives the **shelf**: the direct competitors a user sees beside this app in search results.
- `--name` gives the **benchmarks**: six to ten of the best-designed, best-known apps of the wider category. These set
  the quality bar. Choose them yourself from what you know of the category, and ask the user which apps they admire.
  For an IPTV player that is Netflix, Apple TV, Disney+, HBO Max, Prime Video, YouTube, Plex, Infuse, VLC.
- Pass `--id <own app id>` to include the current icon, `--platform tvos` or `--country tr` when relevant.

**Open `research/competitors.png` and study it.** Then write `icon-work/category-analysis.md` using the template and
method in `references/research.md`: what the shelf has in common (so you can leave it), what the benchmarks have in
common (so you can match it), which colours are taken, which are free, and the three to five rules this category's
best icons obey. This file is the brief's backbone; the user should be able to read it and nod.

No network? See the fallback in `references/research.md`. Do not skip the study and design from memory: memory of
what icons look like is exactly what produces generic work.

### 3. Concepts on paper

Read `references/icon-craft.md` (what separates a premium icon from a logo on a tile) and
`references/failure-modes.md` (the specific ways AI-drawn icons go wrong; it is short and it will save a round).

Write eight to twelve one-line concepts, each naming **subject, ground, material and the one ownable twist**. Rules:

- **At most a quarter may be based on the app's initial**, and at most one letter concept may reach the final three.
  The initial is the first idea everyone has; a set of three letters is one concept shown three times.
- **Every concept needs a reason a stranger can see.** State it in one sentence that links the mark to what the app
  does (for a player: a screen, a play form, light, channels) or to its name. A handsome shape with no link (an
  arch, a pyramid, an animal, a ring) is rejected however well it renders; so is a link that needs explaining.
  The category's own vocabulary is allowed and often right, since most benchmarks use it (a letter, a play form):
  what is required is an ownable twist in the form, not avoidance.
- **No category props.** Film strips, sprocket holes, marquee bulbs, projector beams, clapperboards, antennas, reels
  and their equivalents in other categories are clip art. Attaching one to a letter or shape is decoration, not an
  idea. A category cue is allowed only when it *is* the mark's geometry (a fold that points forward, a cut that makes
  a screen proportion) and the mark is still complete with nothing added.
- Discard any concept that describes a competitor equally well.

**Silhouette round first.** Draw all surviving concepts as flat two-colour shapes (ground plus mark, no gradients,
no shadows, ten minutes each) and put them on `peers.png` and `home.png`. Choose the three whose bare silhouette
already holds its place beside the benchmarks and differ most from each other. A concept that needs its lighting to
look good is not chosen. At least one must leave the shelf's dominant colour; where equity exists, one keeps it.

**Then ask the user, before any polishing.** Show the silhouette sheet with the one-sentence reasons and ask which
directions to pursue and which to drop. This costs them a minute and saves whole rounds spent finishing ideas they
would never accept. Do not skip it because the brief says to work autonomously; ask once, then proceed.

### 4. Build

Draw each concept as a 1024 × 1024 SVG, full-bleed and square-cornered, with layers:

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">
  <defs>…gradients, filters…</defs>
  <g id="background">…opaque full-canvas ground…</g>
  <g id="midground">…optional…</g>
  <g id="foreground">…the mark…</g>
</svg>
```

Compute geometry rather than eyeballing it: for anything with facets, repeated angles or optical corrections, write a
small script that emits the SVG from parameters, so a refinement is a number change and not a redraw. Build light and
depth with the recipes in `references/svg-materials.md`. Save every round under a new name (`r1/`, `r2/`…).

### 4b. Image-model candidates (when a kie.ai key is available)

Code-drawn SVG is strong at simple graphic marks and weak at rich material, soft form and anything illustrated. An
image model has the opposite profile, and it can invent form, which code cannot. So unless the user declines, run an
image-model exploration and let the same sheets and the same blind gate judge its best results beside the SVG ones:

```bash
python3 scripts/generate_concepts.py --out icon-work/gen --name <concept> --n 2 \
    --prompt "An origami letter M folded from amber paper, studio photo, near-black backdrop" [--model gpt-image]
```

The key comes from `$KIE_API_KEY` or a `.env` file (`--env-file`). If it is not found, ask the user for it in one
sentence; do not silently skip this step or switch to another service. Read `references/image-models.md` first: how
to write the prompt, which model to use, how to pick, and how to turn a chosen raster into a production master.
Prompts are one or two short sentences describing a real object in a real material; long specifications produce
clip art. Use it for exploration by volume: eight to twelve different prompts, three or four variants each, no `--ref`, all
on one `explore.png` sheet (`icon_lineup.py --only explore`) that the user picks from by eye. Then refine the
picks and carry them forward as candidates. Do not hand the model your own SVG silhouette to "finish": that
returns the same weak shape with a stock bevel. The concept rules of step 3 apply unchanged.

### 5. Look, measure, compare (repeat until it holds up)

```bash
python3 scripts/icon_audit.py r1/*.svg --competitors icon-work/research/competitors.json
python3 scripts/icon_lineup.py r1/*.svg --names "A …" "B …" --competitors icon-work/research/competitors.json \
    --out-dir r1/lineup --subtitle "<store subtitle>"
```

The audit catches what can be measured (hairlines, weak contrast, timid or crowded marks, detail that dies at 60 pt,
muddy grounds, look-alikes, colours the shelf already owns). The lineup produces the four sheets that matter:

| Sheet | Question it answers |
|---|---|
| `peers.png` | Between the benchmarks at the same size: finished work, or a draft among finished work? |
| `shelf.png` | In App Store search results among direct competitors: where does the eye land, what looks trustworthy? |
| `home.png` | On a Home Screen, light and dark, and down to 29 px: can you find it, does the idea survive? |
| `blind-<name>.png` | One per candidate, unlabelled among real icons, for the blind review in step 6. |

**Open every sheet, every round.** Before judging, describe in plain words what is literally visible in your icon at
60 pt ("a pale yellow square with a dark M"), then compare that with what you meant. The gap between the two is the
work list. Follow the protocol in `references/review-loop.md`; expect at least two rounds, usually three.

### 6. Blind review

Your own eye is biased toward your own intent. Before showing the user, get an independent read of each
`blind-<name>.png` (one candidate, unlabelled among real icons) from a reviewer with no context:

- With a subagent tool (Claude Code `Agent`/`Task`): start a fresh agent per sheet (in parallel), give it only the image path and the
  prompt in `references/review-loop.md` §3. It must not see your concepts' names, the key file or this conversation.
- Without one: do the cold-read version in the same section.

Reviewers rank famous brands first and single out whatever they do not recognise, so an absolute place means
nothing: a real, well-made but lesser-known icon lands near the bottom of a sheet of giants. Each blind sheet
therefore carries controls, named in its key file: **pro controls** (the least-famous benchmarks; fetch three or
four well-designed, lesser-known apps for this) and **shelf controls** (ordinary competitors). Read the candidate
against them. It passes when:

- (a) it ranks above every shelf control;
- (b) it ranks at or above the lowest pro control, or within one place of it;
- (c) it is not listed as amateur, unless a pro control is listed too (then the listing is noise);
- (d) its purpose is not confidently misread as another category, and it does not read as a letter other than the
  app's initial (a ring is an O). A missing category guess is not a failure: most benchmarks would not pass that.

If the pro controls themselves rank below the shelf controls, the review is unusable: say so and re-run it once
with another seed. **The gate decides what you recommend, not what the user may see**: always show the best two or
three with the reviewer's words, marked passed or failed. The audit measures defects, not quality. A failed candidate gets one repair round; if it fails again the concept is dead and you go
back to step 3 for a different idea, not a different finish. Fix what the review names (it is nearly always right
about weaknesses, even when its proposed fix is not), then re-run step 5.

### 7. Show the user

Recommend only candidates that passed the gate. If none passed, say so in the first sentence, still show the best
two or three with the reviewer's words and the control results, and propose the next move.

Show the peer, shelf and home sheets, not isolated 1024 px renders, with one or two lines per concept (idea, why it
fits this app and this shelf, one honest risk) and your recommendation. Include the category analysis in two or three
sentences so the choice is judged against the category and not against taste alone. Then stop and let them choose or
steer. In Claude Code or claude.ai, a single page with the sheets and the notes is a good way to present it.

### 8. Deliver the chosen icon

Refine the chosen direction once more against the sheets, then:

```bash
python3 scripts/export_app_icons.py final/icon.svg --platforms ios tvos android macos web --out final/export
```

A raster master (`final/icon.png`, 2048 px or larger) is accepted too; see `references/image-models.md` §5 for
getting layers out of it.

This writes the opaque 1024 px App Store icon, `AppIcon.appiconset`, layered tvOS image stacks, Android adaptive
icons, the macOS set and web icons. Platform rules, dark and tinted variants, Liquid Glass / Icon Composer and what
needs the user's hands in Xcode are in `references/platforms.md`. **Look at the tvOS wide preview and one small
export** before handing over, and say plainly which variants you did not build.

## Rules that hold throughout

- **One subject, one idea.** A second object is a second icon. No scenes, no UI screenshots, no words (a wordmark only
  when the brand *is* the word and it is short, like the benchmarks that do it).
- **Subtract.** For every element, ask whether the icon survives without it. If it does, remove it. The benchmarks
  are one shape with one finish; repeated small parts (holes, dots, rays, stripes) are what make an icon look drawn
  by a child.
- **Mass before detail.** The mark fills roughly 55–80 % of the canvas and reads as a silhouette. Nothing thinner than
  2.5 % of the canvas.
- **Light is designed, not sprinkled.** One light direction; ground, mark and shadow agree with it. A flat icon is a
  valid choice only when proportion and colour are strong enough to carry it next to the benchmarks.
- **Own a colour on the shelf.** If nine of ten competitors are blue, blue is camouflage.
- **Full-bleed square, no baked corners, no transparency.** The system applies the mask.
- **Never copy.** Benchmarks define the level, not the form. Anything a user could mistake for another app is out, and
  the audit's look-alike warning is a stop sign.
- **Evidence over opinion.** Do not tell the user an icon "works at small sizes" or "stands out": show the sheet.

## Honesty

- Say what you did not do: no render, no blind review, no network research. Never describe a sheet you did not open.
- Trademark clearance is not something this skill can give; recommend a search before launch for letterform marks.
- Fetched icons are their owners' trademarks: study material only, never shipped or redistributed.
- SVG built in code has a ceiling. It reaches the clean, graphic, lit style of many top icons; it does not produce
  illustrated or photoreal icons. Image-model candidates (step 4b) cover that side; say which candidates are which.
- An image-model result is a raster: no layers for tvOS parallax or Icon Composer until it is rebuilt or separated,
  and its originality cannot be guaranteed. Check the look-alike warning and tell the user both things.

## Reference map

| Read | When |
|---|---|
| `references/research.md` | Step 2: choosing terms and benchmarks, reading the contact sheet, the analysis template, offline fallback |
| `references/icon-craft.md` | Step 3–4: anatomy, proportion, colour, depth, kinds of idea, what "premium" consists of |
| `references/failure-modes.md` | Before building and before every review: the recurring mistakes and their fixes |
| `references/svg-materials.md` | Step 4: tested SVG recipes for grounds, facets, folds, shadows, glows, glass, highlights |
| `references/review-loop.md` | Step 5–6: how to look, the round structure, the blind-review prompt, when to stop |
| `references/image-models.md` | Step 4b: prompts for image models, choosing results, raster-to-vector, what a raster master cannot do |
| `references/platforms.md` | Step 1 and 8: iOS, iPadOS, tvOS, macOS, watchOS, visionOS, Android, web; layers, variants, export |
| `templates/category-analysis.md` | Skeleton for the analysis file |

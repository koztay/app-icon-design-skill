# Research: learning the app and the category

The point of research is to replace "what I think app icons look like" with "what this category's icons actually look
like". Every finding should change a design decision; if it would not, it is not a finding.

## 1. Reading the app

`app_scan.py` gives you facts. Looking gives you the rest. Open the current icon and a few screenshots and note:

- **The product's own palette and mood.** Is the UI dark and cinematic, light and airy, playful, dense? The icon is the
  first frame of this UI; a pastel icon on a black cinematic app is a broken promise.
- **Signature elements.** A recurring shape, a highlight colour, a distinctive control. These are candidates for the
  icon's material or accent, not for its subject (do not draw the UI).
- **Equity in the current icon.** List its parts (ground colour, letter, objects). For each, ask whether an existing
  user would miss it. Usually one thing carries recognition (a colour, a letter) and the rest is clutter. Keep the
  one, redraw everything else.
- **The name.** Its meaning, initial letter, any image it carries (a Latin superlative suggests scale, Rome, a summit).
  Names are the richest source of ownable ideas, because competitors do not share them.

Write the five-word description and the single feeling at the top of the analysis file. If you cannot, ask the user.

## 2. Choosing what to fetch

Three sets, with different jobs:

| Set | Flag | Job | How to choose |
|---|---|---|---|
| Shelf | `--term` | Shows what you must stand apart from | Two or three phrasings a real user would type. Use the app's store keywords and subtitle if found. |
| Benchmarks | `--name` | Sets the level of craft you must reach | Six to ten apps that lead the *wider* category in design and reach, whatever their size. Add any the user admires. |
| Chart | `--chart` | Shows the category at large | Optional. Useful when the shelf is thin or the app has no clear competitors. |

Include three or four **well-designed but lesser-known** apps among the benchmarks (for video: Infuse, Channels,
Kodi, Mubi rather than only the giants). They are the controls of the blind review: what a professional icon
without fame scores.

Benchmarks are deliberately not the direct competitors. A niche shelf is often uniformly weak, and matching it
produces another weak icon. The benchmarks answer "what does excellent look like for an app of this kind".

Examples of benchmark sets (verify by fetching; rosters and icons change):

- Video / IPTV / media player: Netflix, Apple TV, Disney+, HBO Max, Prime Video, YouTube, Plex, Infuse, VLC
- Finance / banking: Revolut, Wise, Monzo, Robinhood, Cash App, N26, Coinbase
- Notes / productivity: Notion, Things 3, Bear, Craft, Linear, Todoist, Fantastical
- Fitness / health: Strava, Nike Run Club, Calm, Headspace, Oura, Gentler Streak
- Developer / utilities: Xcode, Working Copy, Proxyman, Raycast, 1Password, Tailscale

Use `--platform tvos` for a tvOS app (icons there are wide and layered) and `--country` for the user's main market.

## 3. Reading the contact sheet

Open `research/competitors.png`. Go through it twice.

**First pass, the shelf, squinting.** What is the shelf made of? Count roughly:

- ground colours (the report gives the tally);
- subjects (how many show the same object, how many are words in a box);
- how many rely on text that is unreadable at 60 pt;
- how many look alike enough to be confused.

The shelf's majority is your list of things *not* to do. In a real run for an IPTV player, 23 of 30 shelf icons had a
blue or purple ground and most showed a television with antennas and the letters "IPTV". The conclusion writes
itself: no blue, no purple, no television, no "IPTV".

**Second pass, the benchmarks, one at a time.** For each, write one line in the table: ground, mark, and *what carries
the quality*. Force yourself to name the mechanism:

- one subject at a large scale, with a silhouette you could cut out of paper;
- a restrained palette: one hero hue on black, white or a saturated ground;
- depth from a single device (a fold, a soft shadow, a gradient that implies a light), never from effects stacked up;
- a ground that is designed (a vignette, a slow gradient), not a default fill;
- nothing that needs reading, apart from wordmarks short enough to be shapes.

Then write the three to five observations they share. These become the rules for the icon. Typical ones:

> 1. Black or near-black grounds dominate; the colour lives in the mark.
> 2. The mark is a single letterform or symbol filling 60–80 % of the width.
> 3. Each has exactly one dimensional device: Netflix's folded ribbon, Infuse's folded play shape.
> 4. No icon explains the product. None shows a TV.

**Third, find the gap.** Compare the two passes: which colours are unowned on the shelf *and* credible next to the
benchmarks? Which kind of mark is absent from the shelf? That intersection is where the icon should live.

## 4. The numbers in `competitors.md`

Use them to check your reading, not to replace it:

- `Ground` family tallies tell you which colours are crowded.
- `Glyph w×h` medians give the scale to aim for. 100 % means the artwork bleeds or has a glow reaching the edge.
- `Contrast` shows how hard the benchmarks separate mark from ground.

The measurements treat every icon as "a mark on a ground"; for illustrated or full-bleed icons they are rough.

## 5. Writing the analysis

Copy `templates/category-analysis.md` to `icon-work/category-analysis.md` and fill every line with something
observed. Keep it to one page. Good analysis reads like instructions to a designer; bad analysis reads like praise.

- Bad: "The benchmarks are clean, modern and premium."
- Good: "Seven of ten benchmarks put one mark on a ground darker than L 0.25; the mark is 60–80 % wide; none has
  more than one hue besides neutrals."

## 6. When there is no network

In order of preference:

1. Ask the user to drop competitor and benchmark icons (or screenshots of the store search page) into
   `icon-work/research/icons/`, then pass them to `icon_lineup.py --refs`.
2. Use a web search or fetch tool to find the icons and save them as PNG the same way.
3. If neither is possible, say clearly that the category study is from memory and therefore unreliable, write the
   analysis as hypotheses, and make the first thing you ask the user: "which three apps should this sit beside?"

## 7. Limits

- The iTunes Search API covers Apple's stores. For Android-only apps the same apps usually exist on iOS; otherwise
  collect Play Store icons by hand.
- Search order from the API approximates, but is not identical to, what the App Store app shows.
- Fetched icons are trademarks of their owners. They are reference material for this analysis only; never ship,
  trace or publish them. Keep `research/` out of the app's repository.

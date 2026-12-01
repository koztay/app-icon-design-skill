# App Icon Design Skill, optimized for Claude

[![Tests](https://github.com/koztay/app-icon-design-skill/actions/workflows/test.yml/badge.svg)](https://github.com/koztay/app-icon-design-skill/actions/workflows/test.yml)

> **Fork notice.** This project is a fork of
> [kaankiziltug/logo-design-skill](https://github.com/kaankiziltug/logo-design-skill) (MIT), a thorough logo-design
> skill by [@kaankiziltug](https://github.com/kaankiziltug). The original skill is kept intact in
> `skills/logo-design` and all credit for it belongs to its author
> ([sponsor the original author](https://github.com/sponsors/kaankiziltug)). This fork adds a second skill,
> `app-icon-design`, built for one job the original was not designed for: **App Store-quality app icons**, written
> around how Claude actually works and fails.

## Why this fork exists

Ask a model for an app icon and you tend to get a logo on a square: the app's initial in a geometric sans, a play
triangle, a simplified piece of the UI. Each looks acceptable alone at 1024 px and like a placeholder on a phone,
next to the apps it has to compete with. That happened to us twice, with two different Claude models, given the
code, the screenshots and the old icon.

The cause was not drawing ability. The model never looked at the category, and never looked at its own work the way
a user meets it. So this skill makes those two acts impossible to skip:

1. **It studies the real category first.** It scans your project, then downloads the actual App Store icons of your
   direct competitors and of the best-designed apps in the wider category (for an IPTV player: Netflix, Apple TV,
   Disney+, HBO Max, Plex, Infuse…), measures them, and writes down what that standard consists of.
2. **It judges every round on the shelf.** Candidates are rendered into App Store search results, a Home Screen at
   true size and a row of category leaders, then sent, unlabelled and mixed among real icons, to a blind reviewer
   that has no idea which one is the draft.

## What it does

| Step | Tool | Output |
|---|---|---|
| Learn the app | `app_scan.py` | name, platforms, current icon (measured), brand colours from asset catalogs and theme files, fonts, store text, screenshots to look at |
| Study the category | `fetch_store_icons.py` | real icons of the shelf and the benchmarks, a contact sheet, a measured report (ground colours, mark scale, contrast) |
| Design | SVG + `references/` | layered 1024 px masters with deliberate light: grounds, folds, facets, layers, shadows, glows |
| Measure | `icon_audit.py` | hairlines, ghost strokes, timid or crowded marks, weak contrast, detail that dies at 60 pt, muddy grounds, look-alikes, colours the shelf already owns |
| Compare | `icon_lineup.py` | peer sheet, App Store shelf sheet, Home Screen sheet with size ladder, one blind-review sheet per candidate |
| Deliver | `export_app_icons.py` | opaque 1024 px App Store icon, `AppIcon.appiconset` (with dark and tinted), layered tvOS image stacks, Android adaptive icons, macOS set, web icons, separated layers for Icon Composer |

All scripts are dependency-free Python 3.9+. Rendering needs `rsvg-convert` (librsvg) or a Chromium-based browser.
Fetching uses Apple's public iTunes Search API: no key, no account, and only your search terms are sent.

![Three of the material recipes from references/svg-materials.md: fold on a dark stage, volume with inner highlight on a saturated ground, layers on a light ground](docs/images/app-icon-materials.png)

*Material recipes from `references/svg-materials.md`, rendered with librsvg. The repository contains no third-party
icons; comparison sheets are generated on your machine.*

## Optimized for Claude

The skill is written against observed Claude behaviour rather than general design advice:

- **A catalogue of Claude's own failure modes** (`references/failure-modes.md`): the default concept set, the UI drawn
  as an icon, timid scale, wiry strokes, ghost decoration, mud, flat-by-default, judging at 1024 px, reading intent
  into pixels. Each has a tell that shows up in the audit or on a sheet.
- **Vision-first loop.** Claude opens the contact sheet before designing and every lineup sheet every round, and
  must describe literally what is visible at 60 pt before judging it.
- **Blind review with a fresh subagent.** In Claude Code the skill starts a separate agent that receives only an
  unlabelled sheet. In our runs this review was blunt and specific where the designing model was satisfied: it named
  "no category cue", "recedes on a dark wallpaper" and "muddy facets", and those findings drove the next round.
- **Computed geometry.** Icons are generated from small parameterised scripts, so a refinement is a number change.
- **Progressive disclosure.** A short `SKILL.md` with the workflow; six focused reference files loaded when needed.
- **Honest limits.** The skill states what code-drawn SVG can and cannot reach, and tells the user what was not built.

It follows the Agent Skills format, so it also loads in other agents that support skills; the blind review then
falls back to a stricter cold read.

## Install

### Claude Code (plugin)

```
/plugin marketplace add koztay/app-icon-design-skill
/plugin install app-icon-design@app-icon-design-skill
```

This installs both skills: `app-icon-design` and the original `logo-design`.

### Claude Code (manual)

```bash
git clone https://github.com/koztay/app-icon-design-skill
cp -r app-icon-design-skill/skills/app-icon-design ~/.claude/skills/app-icon-design
```

### Claude.ai / Claude Desktop

Run `python tools/package_skill.py` and upload `dist/app-icon-design.zip` under Settings → Capabilities → Skills.
Fetching competitor icons needs network access to `itunes.apple.com` and `mzstatic.com`; without it the skill asks
you for reference icons instead.

### Renderer

```bash
brew install librsvg            # macOS
sudo apt install librsvg2-bin   # Debian / Ubuntu
```

## Use

In the app's folder:

> Design a new App Store icon for this app. It's an IPTV player for iPhone and Apple TV. I want it at the level of
> Netflix and Apple TV, not of the other IPTV apps.

Or critique an existing one:

> Here is my icon. Why does it look amateur next to Revolut and Wise?

Claude will scan the project, fetch and analyse the category, show you concepts on the comparison sheets with a
recommendation, and export the platform files once you choose.

The scripts also work on their own:

```bash
S=skills/app-icon-design/scripts
python3 $S/app_scan.py ~/code/MyApp --out icon-work --lookup
python3 $S/fetch_store_icons.py --term "iptv player" --name Netflix --name "Apple TV" --name Plex --out icon-work/research
python3 $S/icon_audit.py concept-a.svg --competitors icon-work/research/competitors.json
python3 $S/icon_lineup.py concept-a.svg concept-b.svg --competitors icon-work/research/competitors.json --out-dir lineup
python3 $S/export_app_icons.py final.svg --platforms ios tvos android macos web --out export
```

## What changed from the upstream project

| | Upstream `logo-design` | This fork's `app-icon-design` |
|---|---|---|
| Subject | Logos and identity systems; app icon as an export variant | The app icon itself |
| Input | A brief from the user | The app's project folder, plus the brief |
| References | Bundled library of 1,400+ SVG logos (tech-heavy) | Live App Store icons of the app's own shelf and benchmarks |
| Style rules | Black first, flat, no gradients or filters | Ground, mark and light designed together; tested material recipes |
| Testing | Test sheet of the mark alone; shelf test against library logos | Peer, shelf and Home Screen sheets against real competitor icons; blind review |
| Audit | Logo production-readiness | Icon readability: scale, mass, contrast, small-size detail, mud, look-alikes, shelf colour |
| Export | Favicon and generic app-icon squares | App Store RGB master, appiconset with appearances, tvOS image stacks, Android adaptive, macOS, layers |
| Removed | | Upstream's traffic-analytics tooling and funding file (not applicable to a fork) |

For wordmarks, lockups, brand guidelines and identity systems, use the included `logo-design` skill; its
documentation is in [docs/logo-design.md](docs/logo-design.md).

## Limits

- Code-drawn SVG reaches the clean, graphic, lit style of most top icons. It does not produce illustrated or
  photoreal icons; where a category's standard is illustration, the skill says so.
- The iTunes Search API covers Apple's stores. Android-only categories need icons collected by hand.
- Icon Composer `.icon` files (Liquid Glass) and tvOS Top Shelf images are not generated; layers are exported for them.
- No tool can clear a trademark. Search before launching a letterform mark.

## Development

```bash
python tools/smoke_test.py            # upstream logo-design scripts
python tools/smoke_test_app_icon.py   # app-icon-design scripts, offline
python -m unittest discover -s tests -v
```

## License and trademarks

MIT, as upstream: see [LICENSE](LICENSE) (copyright of the original work remains with kaankiziltug; additions in
this fork are released under the same licence). Logos in `skills/logo-design/assets/library/svg/` and any icons the
tools download are trademarks of their owners and are not covered by the licence: see [TRADEMARKS.md](TRADEMARKS.md).
This project is not affiliated with Anthropic or Apple.

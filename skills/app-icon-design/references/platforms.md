# Platforms: what each one needs

Platform rules change yearly. The facts below are stable as far as they go; before a store submission, check the
current Apple Human Interface Guidelines ("App icons") and Android's adaptive icon documentation, and prefer what
Xcode or Android Studio tells you over this file.

## One master, built for all of them

Draw a single 1024 × 1024 SVG:

- full-bleed, square corners, fully opaque ground (every platform applies its own mask);
- important content inside the central ~80 % (masks differ: iOS squircle, Android circle or squircle, tvOS wide);
- top-level groups `background`, optional `midground`, `foreground`, so layered formats can be exported;
- the mark designed to sit well in a square *and* in a 5:3 frame if tvOS is a target.

`export_app_icons.py` turns that master into the sets below.

## iOS and iPadOS

- Xcode 14 and later accept a **single 1024 px image** per appearance and generate the rest. The export writes
  `AppIcon.appiconset` with `icon-1024.png` as opaque RGB (no alpha channel; App Store Connect rejects alpha).
- Do not round the corners, add a border or bake a gloss.
- **Appearances (iOS 18 and later):** besides the default icon, the system can show a *dark* and a *tinted* version.
  - Dark: usually the same mark on a transparent or dark ground with slightly brighter colours. Pass `--dark dark.svg`.
  - Tinted: a greyscale image (the mark light on black); the system colours it. Pass `--tinted tinted.svg`.
  - If you do not supply them the system derives its own, which can look poor on gradient-heavy icons. Tell the user
    whether you built them.
- **Liquid Glass (iOS 26 / macOS 26 and later):** Apple's Icon Composer builds a layered `.icon` file from separate
  layer images and applies glass, specular and tint effects per layer. This skill cannot write `.icon` files. Export
  with `--platforms layers` to get one SVG and PNG per layer, then tell the user to drop them into Icon Composer
  (background as the fill, the others as layers) and add the `.icon` file to the Xcode target. A plain 1024 px PNG
  remains valid and is what older systems use.
- The icon appears at 60 pt (Home Screen), 40 pt (Spotlight), 29 pt (Settings), 38 pt and 20 pt (notifications).

## tvOS

- Icons are **wide (5:3) and layered**: two to five layers that shift with parallax when focused.
- Sizes: App Icon 400 × 240 pt (@1x and @2x), App Store icon 1280 × 768 px. Both are *image stacks*.
- The export writes `App Icon.imagestack` and `App Icon - App Store.imagestack` (Back, optional Middle, Front) and a
  flat `preview-1280x768.png`. The background layer is scaled to cover the wide frame; the other layers are fitted to
  the height (`--tv-scale`, default 0.86 of the height; reduce it if the mark feels cramped).
- **Look at the preview.** A mark designed for a square can look small and lost in a wide frame. Common fixes: a larger
  `--tv-scale`, or a dedicated wide composition (mark plus short wordmark) drawn as a separate 1280 × 768 master.
- The background layer must be opaque and fill the frame; upper layers are transparent outside the artwork. Keep
  layers simple and leave a safe margin, since layers are cropped slightly as they move.
- A complete tvOS Brand Assets folder also needs **Top Shelf** images (1920 × 720 and 2320 × 720 wide variants).
  These are banners, not icons; the export does not make them. Say so.
- In Xcode: open the asset catalog, select the tvOS "App Icon & Top Shelf Image" brand asset, and drag the two
  `.imagestack` folders onto the matching slots (or replace the folders on disk and keep the catalog's
  `Contents.json` entries).

## macOS

- macOS icons are not full-bleed: the artwork sits in a rounded rectangle of about 824 px on the 1024 canvas with a
  soft drop shadow. The export builds that shape and writes all sizes from 16 to 1024 px.
- On macOS 26 and later, Icon Composer `.icon` files are preferred, as on iOS.
- Check the 16 and 32 px images: they appear in the menu bar, Finder lists and the Dock at small sizes.

## watchOS and visionOS

- watchOS: a single 1024 px square, masked to a circle. Keep content well inside the circle.
- visionOS: a layered, circular icon (up to three 1024 px square layers) with a glass effect applied by the system.
  Use the exported layers.

## Android

- **Adaptive icons**: a 108 × 108 dp foreground and background, of which the launcher shows a masked 72 dp window
  (circle, squircle or rounded square, depending on the device). Keep the mark inside the central 66 dp.
- The export writes `mipmap-*/ic_launcher_foreground.png` and `ic_launcher_background.png` (the master scaled so its
  full canvas is the visible window), `mipmap-anydpi-v26/ic_launcher.xml`, legacy `ic_launcher.png` and
  `ic_launcher_round.png`, and `play-store-512.png`.
- **Themed icons (Android 13 and later)** need a monochrome layer: pass `--tinted-glyph glyph.svg` (the mark as one
  flat colour on transparent).
- Play Store listing icon: 512 × 512 px, 32-bit PNG; the store rounds the corners.

## Web

`favicon-16/32/48.png` (rounded), `apple-touch-icon.png` (180 px, square, opaque), `icon-192.png` and `icon-512.png`
for a web manifest. For a full favicon and manifest kit, the `logo-design` skill's `export_variants.py --web-icons`
writes the `.ico`, manifest and `<head>` snippet.

## Handover checklist

- [ ] `icon-1024.png` is 1024 × 1024, opaque RGB, no rounded corners.
- [ ] Looked at: the 29 px rung of the ladder, the tvOS wide preview, the Android circle crop, the macOS 16 px image.
- [ ] Stated which variants exist (dark, tinted, monochrome, Top Shelf, `.icon`) and which the user must still make.
- [ ] Master SVG, its generator script and the layer files are included.
- [ ] `research/` (other companies' icons) is not copied into the app repository.
- [ ] Recommended a trademark check for letterform marks before launch.

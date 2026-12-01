#!/usr/bin/env python3
"""Package the skill as zip files for upload (e.g. claude.ai → Settings → Capabilities → Skills).

  python tools/package_skill.py          # dist/app-icon-design.zip + dist/logo-design.zip (full) + dist/logo-design-lite.zip

The lite package leaves out the 1,400+ SVG files and gallery.html (catalog metadata, scripts and all
references are kept) for platforms with upload size limits.
"""
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "logo-design")
DIST = os.path.join(ROOT, "dist")
SKIP_DIRS = {"__pycache__", ".DS_Store"}


def build_icon_skill():
    src = os.path.join(ROOT, "skills", "app-icon-design")
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, "app-icon-design.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for dirpath, dirnames, filenames in os.walk(src):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for fn in filenames:
                if fn in SKIP_DIRS or fn.endswith(".pyc"):
                    continue
                full = os.path.join(dirpath, fn)
                z.write(full, os.path.join("app-icon-design", os.path.relpath(full, src)))
    print(f"{out}  {os.path.getsize(out) / 1e6:.2f} MB")


def build(name, lite):
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, name)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for dirpath, dirnames, filenames in os.walk(SKILL):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            rel_dir = os.path.relpath(dirpath, SKILL)
            if lite and rel_dir.replace(os.sep, "/").startswith("assets/library/svg"):
                continue
            for fn in filenames:
                if fn in SKIP_DIRS or fn.endswith(".pyc"):
                    continue
                if lite and fn == "gallery.html":
                    continue
                full = os.path.join(dirpath, fn)
                z.write(full, os.path.join("logo-design", os.path.relpath(full, SKILL)))
    print(f"{out}  {os.path.getsize(out) / 1e6:.1f} MB")


if __name__ == "__main__":
    build_icon_skill()
    build("logo-design.zip", lite=False)
    build("logo-design-lite.zip", lite=True)

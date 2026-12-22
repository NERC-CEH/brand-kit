#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["resvg-py==0.5.0", "pillow"]
# ///
"""Generate the PNG logos and icons from the SVGs in logos/.

What it renders, each at PNG_HEIGHT pixels tall:
  - logos/logo-light.svg  -> logos/logo-light.png  (black)
  - logos/logo-dark.svg   -> logos/logo-dark.png   (white)
  - logos/icon.svg        -> logos/icon-light.png  (black)
  - logos/icon.svg        -> logos/icon-dark.png   (white)

icon.svg is drawn in `currentColor`, which has no value outside a page, so
the fill is substituted before rendering.

The fixed-colour logos are used as images, so they must also declare a `width`
and `height` equal to their `viewBox` dimensions. Without them the logo
collapses to nothing in some layouts, such as the Quarto navbar. Both modes
fail if they are missing or wrong.

`--check` compares pixels rather than bytes, with a small tolerance, because
the rasteriser can differ by a shade or two between platforms.

Usage:
    uv run generate_png.py            # write the PNGs
    uv run generate_png.py --check    # exit 1 if any PNG is out of date
"""

import argparse
import io
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import resvg_py
from PIL import Image, ImageChops

HERE = Path(__file__).parent
LOGOS = HERE / "logos"

PNG_HEIGHT = 624

# Largest per-channel difference --check accepts between a committed PNG and a
# fresh render.
TOLERANCE = 2

CURRENT_COLOR = "fill:currentColor"

# output file -> (source SVG, fill to substitute for currentColor, or None)
TARGETS = {
    "logo-light.png": ("logo-light.svg", None),
    "logo-dark.png": ("logo-dark.svg", None),
    "icon-light.png": ("icon.svg", "#000"),
    "icon-dark.png": ("icon.svg", "#fff"),
}


def check_intrinsic_size(source, svg):
    """Reject an SVG whose width and height don't equal its viewBox size."""
    root = ET.fromstring(svg)
    expected = tuple(root.get("viewBox").split()[2:])
    if (root.get("width"), root.get("height")) != expected:
        raise ValueError(
            f'{source} needs width="{expected[0]}" height="{expected[1]}" '
            "to match its viewBox"
        )


def render(source, fill):
    """Render one SVG in logos/ to PNG bytes."""
    svg = (LOGOS / source).read_text()
    if fill is None:
        check_intrinsic_size(source, svg)
    else:
        if CURRENT_COLOR not in svg:
            raise ValueError(f"{source} has no `{CURRENT_COLOR}` to substitute")
        svg = svg.replace(CURRENT_COLOR, f"fill:{fill}")
    return bytes(resvg_py.svg_to_bytes(svg_string=svg, height=PNG_HEIGHT))


def matches(path, png):
    """Whether the PNG at `path` matches `png` to within TOLERANCE."""
    if not path.exists():
        return False
    with Image.open(path) as old, Image.open(io.BytesIO(png)) as new:
        if old.size != new.size:
            return False
        diff = ImageChops.difference(old.convert("RGBA"), new.convert("RGBA"))
        return max(high for _, high in diff.getextrema()) <= TOLERANCE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 1 if any PNG is out of date (does not write)",
    )
    args = parser.parse_args()

    stale = []
    for name, (source, fill) in TARGETS.items():
        path = LOGOS / name
        png = render(source, fill)
        if args.check:
            if not matches(path, png):
                stale.append(name)
            continue
        path.write_bytes(png)
        print(f"Wrote {path.relative_to(HERE)}")

    if stale:
        print(
            f"Out of date: {', '.join(stale)} — run `uv run generate_png.py` "
            "and commit the result.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

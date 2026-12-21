#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["pyyaml"]
# ///
"""Generate brand-marimo.css from _brand.yml.

A self-contained stylesheet for marimo notebooks and apps, used via
``marimo.App(css_file=...)``. It carries the same ``--brand-*`` custom
properties as brand.css, plus a mapping onto marimo's own theme variables.

It is a separate file from brand.css because marimo switches theme with a
``dark`` class on ``<body>`` and is light whenever that class is absent,
whatever the OS preference. brand.css follows ``prefers-color-scheme``, which
would give brand dark colours inside marimo's light theme. Here, dark values
are keyed only on marimo's own dark selectors.

Text colour on ``primary`` (``--brand-on-primary``) has no brand.yml field, so
it is derived: whichever of the mode's foreground and background colours has
the higher WCAG contrast against the mode's primary colour.

Usage:
    uv run generate_marimo_css.py            # write brand-marimo.css
    uv run generate_marimo_css.py --check    # exit 1 if it is out of date
"""

import argparse
import sys
from pathlib import Path

import yaml

from generate_css import (
    MONO_FALLBACK,
    SANS_FALLBACK,
    SEMANTIC_ROLES,
    block,
    bunny_import,
    emit,
)

HERE = Path(__file__).parent
BRAND_YML = HERE / "_brand.yml"
MARIMO_CSS = HERE / "brand-marimo.css"

# marimo's own dark-mode selectors (from its bundled index-*.css). `:root` is
# included so that variables mapped at the root resolve to dark values too.
DARK_SELECTOR = ".dark, :root:has(body.dark)"
# marimo declares its theme variables on both of these.
THEME_SELECTOR = ":root, .marimo"

# marimo variable -> brand variable it takes its value from.
MARIMO_MAP = {
    "--marimo-text-font": "--brand-font-base",
    "--marimo-heading-font": "--brand-font-headings",
    "--marimo-monospace-font": "--brand-font-monospace",
    "--background": "--brand-background",
    "--foreground": "--brand-foreground",
    "--primary": "--brand-primary",
    "--primary-foreground": "--brand-on-primary",
    "--link": "--brand-primary",
    "--link-visited": "--brand-primary",
}


def to_hex(value, palette):
    """Resolve a palette name or literal to an opaque 6-digit hex string."""
    value = palette.get(value, value)
    if not (isinstance(value, str) and value.startswith("#") and len(value) == 7):
        raise SystemExit(f"expected an opaque #RRGGBB colour, got {value!r}")
    return value


def luminance(hex_color):
    """WCAG 2 relative luminance of a #RRGGBB colour."""
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ]
    r, g, b = linear
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    """WCAG 2 contrast ratio between two #RRGGBB colours."""
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def on_colour(color, mode, target_role):
    """The mode's foreground or background colour, whichever reads better on
    `target_role`. Returned as the palette name or literal from _brand.yml."""
    palette = color["palette"]
    target = to_hex(color[target_role][mode], palette)
    candidates = [color["foreground"][mode], color["background"][mode]]
    return max(candidates, key=lambda c: contrast(to_hex(c, palette), target))


def build_css(brand):
    color = brand["color"]
    palette = color["palette"]
    typo = brand.get("typography", {})

    root, light, dark = [], [], []
    for role in SEMANTIC_ROLES:
        if role in color:
            emit(role, color[role], palette, root, light, dark)
    emit(
        "on-primary",
        {mode: on_colour(color, mode, "primary") for mode in ("light", "dark")},
        palette,
        root,
        light,
        dark,
    )
    for key, var, fallback in (
        ("base", "font-base", SANS_FALLBACK),
        ("headings", "font-headings", SANS_FALLBACK),
        ("monospace", "font-monospace", MONO_FALLBACK),
    ):
        spec = typo.get(key) or {}
        if "family" in spec:
            root.append(f'--brand-{var}: "{spec["family"]}", {fallback};')

    root_decls = [
        "/* palette */",
        *(f"--brand-{name}: {value};" for name, value in palette.items()),
        "",
        "/* semantic roles + typography (light) */",
        *root,
    ]
    mapping = [f"{k}: var({v});" for k, v in MARIMO_MAP.items()]

    blocks = [
        (
            "/* AUTO-GENERATED from _brand.yml by generate_marimo_css.py"
            " — DO NOT EDIT. */"
        ),
        bunny_import(typo.get("fonts", [])),
        block(":root", root_decls),
        block(DARK_SELECTOR, dark, "dark mode — marimo's dark theme class"),
        block(THEME_SELECTOR, mapping, "brand -> marimo theme variables"),
    ]
    return "\n\n".join(b for b in blocks if b) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 1 if brand-marimo.css is out of date (does not write)",
    )
    args = parser.parse_args()

    with BRAND_YML.open() as f:
        brand = yaml.safe_load(f)
    css = build_css(brand)

    if args.check:
        current = MARIMO_CSS.read_text() if MARIMO_CSS.exists() else None
        if current != css:
            print(
                "brand-marimo.css is out of date — run "
                "`uv run generate_marimo_css.py` and commit the result.",
                file=sys.stderr,
            )
            return 1
        return 0

    MARIMO_CSS.write_text(css)
    print(f"Wrote {MARIMO_CSS.relative_to(HERE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

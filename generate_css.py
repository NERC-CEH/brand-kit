#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["pyyaml"]
# ///
"""Generate brand.css from _brand.yml.

What it emits into brand.css:
  - a Bunny Fonts @import for the declared `source: bunny` fonts
  - palette colours as            --brand-<name>
  - semantic roles as             --brand-<role>   (referencing palette vars)
  - font / heading / code custom properties

Light values live in :root, and are re-asserted under
`[data-md-color-scheme="default"]`. Dark values are emitted under BOTH
`@media (prefers-color-scheme: dark)` (OS preference) and
`[data-md-color-scheme="slate"]` (Material/Zensical's explicit dark toggle),
so docs sites get brand-driven colours in dark mode either way.

Usage:
    uv run generate_css.py            # write brand.css
    uv run generate_css.py --check    # exit 1 if brand.css is out of date
"""

import argparse
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).parent
BRAND_YML = HERE / "_brand.yml"
BRAND_CSS = HERE / "brand.css"

# Arimo is Arial-metric, so Arial is the ideal local fallback; Cousine is
# Courier-metric. These keep output sane if the Bunny fonts fail to load.
SANS_FALLBACK = "Arial, sans-serif"
MONO_FALLBACK = '"Courier New", monospace'

# Order in which semantic roles are emitted (only those present are written).
SEMANTIC_ROLES = [
    "foreground",
    "background",
    "primary",
    "secondary",
    "tertiary",
    "success",
    "info",
    "warning",
    "danger",
    "light",
    "dark",
]


def resolve(value, palette):
    """Map a colour reference to CSS: a palette name -> var(), else literal."""
    if isinstance(value, str) and value in palette:
        return f"var(--brand-{value})"
    return value  # raw hex (e.g. the danger placeholder) or other literal


def emit(name, spec, palette, root, light, dark):
    """Append `--brand-<name>` to the right block(s).

    spec may be:
      - {light: ..., dark: ...}  -> light to :root AND the light toggle block,
                                    dark to the dark blocks
      - a scalar (palette name / hex) -> :root only (mode-independent)
    """
    if isinstance(spec, dict):
        if "light" in spec:
            decl = f"--brand-{name}: {resolve(spec['light'], palette)};"
            root.append(decl)
            light.append(decl)
        if "dark" in spec:
            dark.append(f"--brand-{name}: {resolve(spec['dark'], palette)};")
    elif spec is not None:
        root.append(f"--brand-{name}: {resolve(spec, palette)};")


def bunny_import(fonts):
    """Build a Bunny Fonts @import URL from `source: bunny` font declarations."""
    families = []
    for font in fonts:
        source = font.get("source")
        if source == "system":
            continue  # system fonts need no loading
        if source != "bunny":
            raise SystemExit(
                f"generate_css.py only knows how to load `source: bunny` fonts; "
                f"got `source: {source}` for {font.get('family')!r}. "
                f"(Self-hosting via `source: file` -> @font-face is not yet "
                f"implemented — see plan.md §6 item 1.)"
            )
        slug = font["family"].lower().replace(" ", "-")
        weights = font.get("weight", [400])
        if isinstance(weights, int):
            weights = [weights]
        styles = font.get("style", ["normal"])
        if isinstance(styles, str):
            styles = [styles]
        variants = [
            f"{w}i" if s == "italic" else f"{w}" for w in weights for s in styles
        ]
        families.append(f"{slug}:{','.join(variants)}")
    if not families:
        return ""
    family_q = "|".join(families)
    return f'@import url("https://fonts.bunny.net/css?family={family_q}&display=swap");'


def block(selector, decls, comment=None, indent="  "):
    """Render one CSS rule block (or '' if there are nothing to declare).

    `decls` may contain bare '' entries to emit blank separator lines; those
    are left un-indented. An optional `comment` is emitted above the selector.
    """
    if not decls:
        return ""
    lines = [f"/* {comment} */"] if comment else []
    lines.append(f"{selector} {{")
    lines += [f"{indent}{d}" if d else "" for d in decls]
    lines.append("}")
    return "\n".join(lines)


def media_block(query, selector, decls, comment=None):
    """Render a nested rule (e.g. `:root` inside `@media`), '' if no decls."""
    if not decls:
        return ""
    inner = "\n".join(
        f"  {ln}" if ln else "" for ln in block(selector, decls).splitlines()
    )
    lines = [f"/* {comment} */"] if comment else []
    lines += [f"{query} {{", inner, "}"]
    return "\n".join(lines)


def build_css(brand):
    color = brand["color"]
    palette = color["palette"]
    typo = brand.get("typography", {})

    root, light, dark = [], [], []

    for role in SEMANTIC_ROLES:
        if role in color:
            emit(role, color[role], palette, root, light, dark)

    # Font families (with metric-compatible fallbacks).
    for key, var, fallback in (
        ("base", "font-base", SANS_FALLBACK),
        ("headings", "font-headings", SANS_FALLBACK),
        ("monospace", "font-monospace", MONO_FALLBACK),
    ):
        spec = typo.get(key) or {}
        if "family" in spec:
            root.append(f'--brand-{var}: "{spec["family"]}", {fallback};')

    # Heading + code colours (light/dark aware).
    emit(
        "headings-color",
        typo.get("headings", {}).get("color"),
        palette,
        root,
        light,
        dark,
    )
    mono_block = typo.get("monospace-block", {})
    emit("code-color", mono_block.get("color"), palette, root, light, dark)
    emit(
        "code-background",
        mono_block.get("background-color"),
        palette,
        root,
        light,
        dark,
    )

    decoration = typo.get("link", {}).get("decoration")
    if decoration is not None:
        root.append(f"--brand-link-decoration: {decoration};")

    palette_lines = [f"--brand-{name}: {value};" for name, value in palette.items()]
    root_decls = [
        "/* palette */",
        *palette_lines,
        "",
        "/* semantic roles + typography (light) */",
        *root,
    ]

    # Each block renders to a self-contained string (or '' when it has no
    # declarations); the file is the non-empty blocks joined by blank lines.
    blocks = [
        "/* AUTO-GENERATED from _brand.yml by generate_css.py — DO NOT EDIT. */",
        bunny_import(typo.get("fonts", [])),
        block(":root", root_decls),
    ]
    if dark:
        # Re-assert light values at the body-level toggle attribute so that a
        # Material/Zensical site set to light mode wins over the OS dark
        # preference above (otherwise: green links on a white page).
        blocks += [
            media_block(
                "@media (prefers-color-scheme: dark)",
                ":root",
                dark,
                "dark mode — OS preference (for consumers without a manual toggle)",
            ),
            block(
                '[data-md-color-scheme="default"]',
                light,
                "light mode — Material/Zensical explicit toggle",
            ),
            block(
                '[data-md-color-scheme="slate"]',
                dark,
                "dark mode — Material/Zensical explicit toggle",
            ),
        ]

    return "\n\n".join(b for b in blocks if b) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 1 if brand.css is out of date (does not write)",
    )
    args = parser.parse_args()

    with BRAND_YML.open() as f:
        brand = yaml.safe_load(f)
    css = build_css(brand)

    if args.check:
        current = BRAND_CSS.read_text() if BRAND_CSS.exists() else None
        if current != css:
            print(
                "brand.css is out of date — run `uv run generate_css.py` and "
                "commit the result.",
                file=sys.stderr,
            )
            return 1
        return 0

    BRAND_CSS.write_text(css)
    print(f"Wrote {BRAND_CSS.relative_to(HERE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

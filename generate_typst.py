#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["pyyaml"]
# ///
"""Generate brand.typ from _brand.yml.

The generated module's headline value is ``brand``, whose values are grouped
into ``meta``, ``logos``, ``colors``, ``roles``, and ``typography`` so
downstream Typst packages can import the brand without importing a collection
of unrelated top-level names. ``colors``, ``roles`` and ``typography`` are also
bound at the top level, so that roles can refer to palette entries by name.

Usage:
    uv run generate_typst.py            # write brand.typ
    uv run generate_typst.py --check    # exit 1 if brand.typ is out of date
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).parent
BRAND_YML = HERE / "_brand.yml"
BRAND_TYP = HERE / "brand.typ"

INDENT = "  "
IDENTIFIER = re.compile(r"[^A-Za-z0-9_]")
# The digit counts Typst's `rgb()` accepts: RGB, RGBA, RRGGBB, RRGGBBAA.
HEX_COLOR = re.compile(r"^#(?:[0-9A-Fa-f]{3,4}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})$")
# Typography keys whose subtree holds colours rather than plain strings.
COLOR_KEYS = frozenset({"color", "background-color"})


def typst_key(key):
    """Convert a YAML key into a valid, stable, easy-to-reference Typst key."""
    result = IDENTIFIER.sub("_", str(key))
    if not result:
        raise ValueError(f"cannot convert empty key {key!r} to a Typst identifier")
    if result[0].isdigit():
        result = f"_{result}"
    return result


def check_keys(mapping, context):
    """Reject two YAML keys that would collide after Typst normalization."""
    converted = {}
    for key in mapping:
        normalized = typst_key(key)
        if normalized in converted:
            raise ValueError(
                f"keys {converted[normalized]!r} and {key!r} in {context} "
                f"both become {normalized!r} in Typst"
            )
        converted[normalized] = key


def string(value):
    """Render a Python string as an escaped Typst string literal."""
    # Typst's only unicode escape is `\u{...}`; it does not recognise JSON's
    # `\uXXXX` and passes it through verbatim, so emit literal UTF-8 instead.
    return json.dumps(value, ensure_ascii=False)


def number(value):
    """Render an int or float as Typst source, avoiding exponent notation."""
    if isinstance(value, int):
        return str(value)
    if not math.isfinite(value):
        raise ValueError(f"unsupported non-finite number {value!r}")
    text = f"{value:.15f}".rstrip("0")
    return f"{text}0" if text.endswith(".") else text


def scalar(value):
    """Render a scalar YAML value as Typst source."""
    if value is None:
        return "none"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return string(value)
    if isinstance(value, (int, float)):
        return number(value)
    raise TypeError(f"unsupported YAML scalar {value!r}")


def mapping(entries, depth):
    """Render dictionary entries with stable multiline formatting."""
    if not entries:
        return "(:)"  # `()` is the empty *array* in Typst
    lines = ["("]
    lines.extend(f"{INDENT * (depth + 1)}{entry}," for entry in entries)
    lines.append(f"{INDENT * depth})")
    return "\n".join(lines)


def array(items, depth):
    """Render an array with stable multiline formatting when non-empty."""
    items = list(items)
    if not items:
        return "()"
    lines = ["("]
    # The trailing comma is what keeps a one-element array from parsing as a
    # parenthesised expression.
    lines.extend(f"{INDENT * (depth + 1)}{item}," for item in items)
    lines.append(f"{INDENT * depth})")
    return "\n".join(lines)


def render(
    value,
    *,
    colors=None,
    color_context=False,
    color_keys=frozenset(),
    context="brand",
    depth=0,
):
    """Render a YAML value, optionally resolving palette references as colors.

    ``color_context`` marks a subtree whose string leaves are colors; it is also
    switched on for any key in ``color_keys``.
    """
    if color_context and isinstance(value, str):
        if colors is not None and value in colors:
            return f"colors.{typst_key(value)}"
        if HEX_COLOR.fullmatch(value):
            return f"rgb({string(value)})"

    if isinstance(value, dict):
        check_keys(value, context)
        entries = [
            f"{typst_key(key)}: "
            + render(
                item,
                colors=colors,
                color_context=color_context or key in color_keys,
                color_keys=color_keys,
                context=f"{context}.{key}",
                depth=depth + 1,
            )
            for key, item in value.items()
        ]
        return mapping(entries, depth)
    if isinstance(value, list):
        return array(
            (
                render(
                    item,
                    colors=colors,
                    color_context=color_context,
                    color_keys=color_keys,
                    context=f"{context}[{index}]",
                    depth=depth + 1,
                )
                for index, item in enumerate(value)
            ),
            depth,
        )
    return scalar(value)


def normalize_logo_references(logos):
    """Rewrite `logo.small/medium/large` image references to normalized keys.

    Those slots name an entry of `logo.images`, whose keys are normalized
    (`logo-light` -> `logo_light`), so the reference has to be normalized too or
    it won't look anything up. Strings that aren't image names are left alone —
    the brand.yml spec also allows a bare path there — as are inline image
    definitions, which are mappings carrying their own `path`.
    """
    images = logos.get("images", {})
    if not isinstance(images, dict):
        raise TypeError("logo.images must be a mapping")

    def resolve(value):
        if isinstance(value, str):
            return typst_key(value) if value in images else value
        if isinstance(value, dict) and "path" not in value:
            return {key: resolve(item) for key, item in value.items()}
        return value

    return {
        key: value if key == "images" else resolve(value)
        for key, value in logos.items()
    }


def colors_block(palette):
    check_keys(palette, "color.palette")
    entries = []
    for key, color in palette.items():
        if not isinstance(color, str) or not HEX_COLOR.fullmatch(color):
            raise ValueError(f"color.palette.{key} must be a hex color, got {color!r}")
        entries.append(f"{typst_key(key)}: rgb({string(color)})")
    return mapping(entries, 0)


def roles_block(color, palette):
    roles = {key: spec for key, spec in color.items() if key != "palette"}
    check_keys(roles, "color")
    entries = [
        f"{typst_key(key)}: "
        + render(
            spec,
            colors=palette,
            color_context=True,
            context=f"color.{key}",
            depth=1,
        )
        for key, spec in roles.items()
    ]
    return mapping(entries, 0)


def typography_block(typography, palette):
    check_keys(typography, "typography")
    entries = [
        f"{typst_key(key)}: "
        + render(
            spec,
            colors=palette,
            color_keys=COLOR_KEYS,
            context=f"typography.{key}",
            depth=1,
        )
        for key, spec in typography.items()
    ]
    return mapping(entries, 0)


def build_typst(brand):
    """Build the complete generated Typst module."""
    color = brand.get("color", {})
    palette = color.get("palette", {})
    if not isinstance(palette, dict):
        raise TypeError("color.palette must be a mapping")

    meta = brand.get("meta", {})
    logos = brand.get("logo", {})
    typography = brand.get("typography", {})
    for name, section in (("meta", meta), ("logo", logos), ("typography", typography)):
        if not isinstance(section, dict):
            raise TypeError(f"{name} must be a mapping")

    lines = [
        "// AUTO-GENERATED from _brand.yml by generate_typst.py. DO NOT EDIT.",
        "// YAML keys containing hyphens are exposed with underscores.",
        "",
        f"#let colors = {colors_block(palette)}",
        "",
        f"#let roles = {roles_block(color, palette)}",
        "",
        f"#let typography = {typography_block(typography, palette)}",
        "",
        "#let brand = "
        + mapping(
            [
                f"meta: {render(meta, context='meta', depth=1)}",
                "logos: "
                + render(normalize_logo_references(logos), context="logo", depth=1),
                "colors: colors",
                "roles: roles",
                "typography: typography",
            ],
            0,
        ),
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 1 if brand.typ is out of date (does not write)",
    )
    args = parser.parse_args()

    try:
        with BRAND_YML.open() as file:
            brand = yaml.safe_load(file)
        typst = build_typst(brand)

        if args.check:
            current = BRAND_TYP.read_text() if BRAND_TYP.exists() else None
            if current != typst:
                print(
                    "brand.typ is out of date — run `uv run generate_typst.py` and "
                    "commit the result.",
                    file=sys.stderr,
                )
                return 1
            return 0

        BRAND_TYP.write_text(typst)
    except (OSError, TypeError, ValueError, yaml.YAMLError) as error:
        print(f"generate_typst.py: {error}", file=sys.stderr)
        return 1

    print(f"Wrote {BRAND_TYP.relative_to(HERE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

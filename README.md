> [!IMPORTANT]
> This is an early-stage proof of concept and has **not** yet been approved for use in UKCEH outputs.
> Please get in touch if you would like to be involved in some way, but otherwise **please don't use this yet!**

# UKCEH brand-kit

This repository serves as a single source of truth for the UKCEH brand spec (colours, fonts, logos) designed to drive visually consistent output across independent toolchains.
In particular, it supports Quarto and Shiny (via the `_brand.yml` mechanism), and static site generates such as Sphinx and Zensical (via `brand.css`).

## Contents

| Path | What it is |
|---|---|
| `_brand.yml` | Colours, typography, logo references. The source of truth. |
| `logos/` | Logo assets — coloured SVG wordmarks (`logo-light`, `logo-dark`) for Quarto's light/dark slots, plus `fill:currentColor` monochrome vectors (`icon.svg`, `logo-mono.svg`) that adapt to text colour when inlined, a favicon (`favicon.svg`) that switches between black and white with the browser's colour scheme, and PNG versions of the logo and icon (`logo-light.png`, `logo-dark.png`, `icon-light.png`, `icon-dark.png`). All are cropped tight to the artwork, with no clear space. |
| `generate_css.py` | Generator: `_brand.yml` → `brand.css`. PEP 723 script, run with `uv`. |
| `brand.css` | CSS custom properties + Bunny Fonts `@import`, for non-Sass consumers. **Automatically generated.** |
| `generate_marimo_css.py` | Generator: `_brand.yml` → `brand-marimo.css`. PEP 723 script, run with `uv`. |
| `brand-marimo.css` | Self-contained stylesheet for marimo notebooks and apps. **Automatically generated.** |
| `generate_typst.py` | Generator: `_brand.yml` → `brand.typ`. PEP 723 script, run with `uv`. |
| `brand.typ` | Typst `brand` namespace for branded document packages. **Automatically generated.** |
| `generate_png.py` | Generator: the logo and icon SVGs → their PNG versions in `logos/`. PEP 723 script, run with `uv`. |
| `.pre-commit-config.yaml` | Enforces generated files stay in sync; lints/formats the generators. |


## Developer setup

### Prerequisites

Ensure that [`uv`](https://docs.astral.sh/uv/) and [`pre-commit`](https://pre-commit.com/) are installed and in your `PATH`.

Install the git hooks:

```sh
pre-commit install
```

That's it.
The generator scripts are [PEP 723](https://peps.python.org/pep-0723/) scripts and `uv` resolves their dependencies (`pyyaml`, and `resvg-py` and `pillow` for the PNGs) automatically.

### Editing the brand

1. Edit `_brand.yml`.
2. Regenerate the derived files:
   ```sh
   uv run generate_css.py
   uv run generate_marimo_css.py
   uv run generate_typst.py
   ```
3. Commit `_brand.yml` and the regenerated files.

The pre-commit hooks reject a commit where any generated file doesn't match what `_brand.yml` would produce.

### Editing the logos

The SVGs in `logos/` are the source; the PNGs are generated from them.
After changing an SVG, run `uv run generate_png.py` and commit the SVG with the regenerated PNGs.
The pre-commit hooks reject a commit where a PNG doesn't match its SVG.

> [!IMPORTANT] `_brand.yml` is the *only* place brand facts are authored. `brand.css` and `brand.typ` are generated from it; do not hand-edit them!


## Consuming the brand

The brand is not expected to change very often, so the idea is to for consumers to pin to a specific tag and re-sync manually if it updates.

### Quarto (HTML, revealjs, dashboards, Typst)

Quarto reads `_brand.yml` natively. Pull it (and the logo assets) into a consumer project with:

```sh
quarto use brand nerc-ceh/brand-kit
```

This copies the brand files into a local `_brand/` directory (committed).
Re-run to re-sync when the brand changes; Quarto prompts per file before overwriting.

### Zensical / Sphinx / MkDocs (CSS-based)

These consume the generated `brand.css`.
They have no Sass pipeline, so the brand is delivered as CSS custom properties.

1. Fetch `brand.css` at a pinned tag into your site (e.g. `docs/stylesheets/`):
   ```sh
   curl -sSfL https://raw.githubusercontent.com/NERC-CEH/brand-kit/v1.0.0/brand.css \
     -o docs/stylesheets/brand.css
   ```
   Treat the fetched file as vendored — gitignore it and don't hand-edit it.
   Fetch the logo/favicon assets you need the same way.
2. Register it **before** your own stylesheet so a small bridge file can map `--brand-*` onto the theme's own variables (e.g. Material's `--md-*`):
   ```toml
   # zensical.toml
   [project]
   extra_css = ["stylesheets/brand.css", "stylesheets/extra.css"]
   ```
3. In `extra.css` (hand-written once), map the brand vars to the theme, e.g.:
   ```css
   :root {
     --md-primary-fg-color: var(--brand-primary);
     --md-typeset-a-color:  var(--brand-primary);
   }
   ```

`brand.css` ships dark-mode values under both `@media (prefers-color-scheme: dark)` and `[data-md-color-scheme="slate"]`, so Material/Zensical dark mode picks up brand colours whether toggled manually or by OS preference.

### marimo

marimo consumes the generated `brand-marimo.css`.
It carries the same `--brand-*` variables as `brand.css`, plus a mapping onto marimo's theme variables (fonts, background, foreground, primary, links).
It is a separate file because marimo switches theme with a `dark` class on `<body>` rather than following the OS preference, so its dark values are keyed on that class instead of `prefers-color-scheme`.

marimo's `css_file` must be a local path, so add a one-line stylesheet next to the notebook that imports the pinned file from jsDelivr:

```css
/* brand.css */
@import url("https://cdn.jsdelivr.net/gh/NERC-CEH/brand-kit@v1.0.0/brand-marimo.css");
```

```python
app = marimo.App(css_file="brand.css")
```

Use jsDelivr rather than `raw.githubusercontent.com`, which serves files as `text/plain` and is refused by browsers as a stylesheet.
This also works for `marimo export html-wasm`, since the browser fetches the stylesheet when the page loads.
For offline use, vendor `brand-marimo.css` itself and point `css_file` at it.

Logos can be loaded the same way, e.g. `mo.image("https://cdn.jsdelivr.net/gh/NERC-CEH/brand-kit@v1.0.0/logos/icon.svg")`.
To have a logo follow the text colour in light and dark mode, inline `logos/logo-mono.svg` or `logos/icon.svg` with `mo.Html(...)`.

> [!WARNING]
> Don't choose colours from `mo.app_meta().theme`.
> It reports the server's configured theme, not what the viewer sees: `?theme=dark` on the URL switches the page but not `app_meta()`, `theme = "system"` always reports `"light"`, and a change in the editor settings only reaches cells that run again.
> `brand-marimo.css` follows the page's actual theme, but colours set from Python (chart series, axis and label colours) do not.
> Use colours that read on both light and dark backgrounds, and leave chart foreground and background colours unset.

The text colour on `primary` (`--brand-on-primary`) is not a brand.yml field; the generator picks whichever of the foreground and background colours has the higher contrast against `primary`.

### Typst packages

Typst consumers can import the generated namespace and use the grouped brand attributes:

```typst
#import "brand.typ": brand

#set text(font: brand.typography.base.family)
#set text(fill: brand.roles.foreground.light)

UKCEH uses #text(fill: brand.colors.water)[water blue].
```

The namespace includes `meta`, `logos`, `colors`, `roles`, and `typography`. YAML keys containing hyphens are exposed with underscores, for example `brand.colors.air_75` and `brand.typography.monospace_block`.

Two things to know when reading `brand`:

- Most roles carry a light/dark pair (`brand.roles.primary.light`), but `brand.roles.light` and `brand.roles.dark` are *neutral UI fills* and are single colours, not pairs.
- `brand.logos.small` and `brand.logos.medium` (and `large`, once set) name an entry of `brand.logos.images`, already normalised, so it can be looked up directly:

  ```typst
  #image(brand.logos.images.at(brand.logos.medium.light).path)
  ```

## Licence

The code and brand definitions in this repository (the generator scripts, `_brand.yml`, `brand.css` and `brand.typ`) are released under the [MIT licence](LICENSE).
The logos in `logos/` are UKCEH trade marks and are not covered by it: see [`logos/NOTICE.md`](logos/NOTICE.md).

## Contact / questions

Please leave an issue or email me (Joe).

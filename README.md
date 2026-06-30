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
| `logos/` | Logo assets — coloured SVG wordmarks (`logo-light`, `logo-dark`) for Quarto's light/dark slots, plus `fill:currentColor` monochrome vectors (`icon.svg`, `logo-mono.svg`) that adapt to text colour when inlined, and PNG raster (`icon.png`). |
| `generate_css.py` | Generator: `_brand.yml` → `brand.css`. PEP 723 script, run with `uv`. |
| `brand.css` | CSS custom properties + Bunny Fonts `@import`, for non-Sass consumers. **Automatically generated.** |
| `.pre-commit-config.yaml` | Enforces `brand.css` stays in sync; lints/formats the generator. |


## Developer setup

### Prerequisites

Ensure that [`uv`](https://docs.astral.sh/uv/) and [`pre-commit`](https://pre-commit.com/) are installed and in your `PATH`.

Install the git hooks:

```sh
pre-commit install
```

That's it.
`generate_css.py` is a [PEP 723](https://peps.python.org/pep-0723/) script and `uv` resolves its dependencies (just `pyyaml`) automatically. 

### Editing the brand

1. Edit `_brand.yml`.
2. Regenerate the CSS:
   ```sh
   uv run generate_css.py
   ```
3. Commit both `_brand.yml` and the regenerated `brand.css`.

The pre-commit hook will reject a commit where `brand.css` doesn't match what `_brand.yml` would produce.

  > [!IMPORTANT] `_brand.yml` is the *only* place brand facts are authored. `brand.css` is generated from it; do not hand-edit `brand.css`!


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

## Contact / questions

Please leave an issue or email me (Joe).

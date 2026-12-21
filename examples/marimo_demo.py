# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "altair",
#     "marimo",
#     "numpy",
#     "pandas",
#     "pyyaml",
# ]
# ///

import marimo

__generated_with = "0.25.2"
app = marimo.App(
    width="medium",
    app_title="UKCEH brand-kit: marimo demo",
    css_file="../brand-marimo.css",
)


@app.cell
def _():
    import re

    import altair as alt
    import marimo as mo
    import numpy as np
    import pandas as pd
    import yaml

    return alt, mo, np, pd, re, yaml


@app.cell
def _(mo, yaml):
    root = mo.notebook_dir().parent
    brand = yaml.safe_load((root / "_brand.yml").read_text())
    palette = brand["color"]["palette"]
    return brand, palette, root


@app.cell
def _(mo, re, root):
    _svg = (root / "logos" / "logo-mono.svg").read_text()
    _svg = re.sub(r'\s(width|height)="[^"]*"', "", _svg, count=2)
    mo.Html(
        f'<div style="height: 56px; width: 212px; margin-bottom: 1rem">{_svg}</div>'
    )
    return


@app.cell
def _(mo):
    mo.md(
        """
        # River flow explorer

        A demonstration of `brand-marimo.css`: fonts, colours, links and the
        logo all come from [`_brand.yml`](https://github.com/NERC-CEH/brand-kit).
        The data are synthetic.

        Inline `code` and code blocks use the monospace font:

        ```python
        app = marimo.App(css_file="brand.css")
        ```
        """
    )
    return


@app.cell
def _(mo):
    catchments = mo.ui.multiselect(
        options=["Thames", "Severn", "Tay"],
        value=["Thames", "Severn", "Tay"],
        label="Catchments",
    )
    window = mo.ui.slider(1, 30, value=7, label="Smoothing window (days)")
    log_scale = mo.ui.switch(label="Log scale")
    mo.hstack([catchments, window, log_scale], justify="start", gap=2)
    return catchments, log_scale, window


@app.cell
def _(np, pd):
    _rng = np.random.default_rng(42)
    _days = pd.date_range("2025-01-01", "2025-12-31", freq="D")
    _season = np.cos(2 * np.pi * (_days.day_of_year - 20) / 365)
    _base = {"Thames": 65, "Severn": 105, "Tay": 170}
    flows = pd.concat(
        [
            pd.DataFrame(
                {
                    "date": _days,
                    "catchment": name,
                    "flow": q
                    * (1 + 0.6 * _season)
                    * np.exp(_rng.normal(0, 0.25, len(_days))),
                }
            )
            for name, q in _base.items()
        ]
    )
    return (flows,)


@app.cell
def _(catchments, flows, window):
    selected = flows[flows["catchment"].isin(catchments.value)].copy()
    selected["smoothed"] = selected.groupby("catchment")["flow"].transform(
        lambda s: s.rolling(window.value, min_periods=1).mean()
    )
    return (selected,)


@app.cell
def _(mo, selected):
    _summary = selected.groupby("catchment")["flow"].agg(["mean", "max"])
    mo.hstack(
        [
            mo.stat(
                f"{row['mean']:.0f} m³/s",
                label=name,
                caption=f"peak {row['max']:.0f} m³/s",
                bordered=True,
            )
            for name, row in _summary.iterrows()
        ],
        justify="start",
    )
    return


@app.cell
def _(alt, brand, log_scale, palette, selected):
    # Placeholder series order pending an agreed data-visualisation palette.
    # One list for both themes, and no foreground/background colours: Python
    # can't tell which theme the viewer sees (see the README), and marimo
    # restyles Vega charts for dark mode when nothing overrides it.
    _series = ["water", "land", "earth"]
    _font = brand["typography"]["base"]["family"]

    alt.Chart(selected).mark_line(strokeWidth=2).encode(
        x=alt.X("date:T", title=None),
        y=alt.Y(
            "smoothed:Q",
            title="Flow (m³/s)",
            scale=alt.Scale(type="log" if log_scale.value else "linear"),
        ),
        color=alt.Color(
            "catchment:N",
            title="Catchment",
            scale=alt.Scale(range=[palette[c] for c in _series]),
        ),
    ).properties(width="container", height=320).configure(font=_font).configure_view(
        stroke=None
    )
    return


@app.cell
def _(mo):
    run = mo.ui.run_button(label="Download report")
    mo.hstack(
        [
            run,
            mo.ui.button(label="Neutral button"),
            mo.ui.text(placeholder="Text input"),
            mo.ui.dropdown(["Daily", "Monthly"], value="Daily"),
        ],
        justify="start",
    )
    return


@app.cell
def _(mo):
    mo.vstack(
        [
            mo.callout(mo.md("**Info.** marimo's own callout colours."), kind="info"),
            mo.callout(
                mo.md("**Success.** Not yet mapped to the brand."), kind="success"
            ),
            mo.callout(mo.md("**Warning.** Not yet mapped to the brand."), kind="warn"),
            mo.callout(
                mo.md("**Danger.** Not yet mapped to the brand."), kind="danger"
            ),
        ]
    )
    return


@app.cell
def _(mo, selected):
    mo.ui.table(selected.head(50), page_size=5)
    return


if __name__ == "__main__":
    app.run()

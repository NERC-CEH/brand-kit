// AUTO-GENERATED from _brand.yml by generate_typst.py. DO NOT EDIT.
// YAML keys containing hyphens are exposed with underscores.

#let colors = (
  black: rgb("#000000"),
  white: rgb("#FFFFFF"),
  air: rgb("#D6EAE6"),
  water: rgb("#477AE2"),
  land: rgb("#90A968"),
  earth: rgb("#D7B7AA"),
  data: rgb("#DBFE52"),
  air_75: rgb("#D6EAE6BF"),
  water_75: rgb("#477AE2BF"),
  land_75: rgb("#90A968BF"),
  earth_75: rgb("#D7B7AABF"),
  data_75: rgb("#DBFE52BF"),
  air_50: rgb("#D6EAE680"),
  water_50: rgb("#477AE280"),
  land_50: rgb("#90A96880"),
  earth_50: rgb("#D7B7AA80"),
  data_50: rgb("#DBFE5280"),
  air_25: rgb("#D6EAE640"),
  water_25: rgb("#477AE240"),
  land_25: rgb("#90A96840"),
  earth_25: rgb("#D7B7AA40"),
  data_25: rgb("#DBFE5240"),
  charcoal: rgb("#333333"),
  light_grey: rgb("#EAEFEC"),
)

#let roles = (
  foreground: (
    light: colors.black,
    dark: colors.white,
  ),
  background: (
    light: colors.white,
    dark: colors.black,
  ),
  primary: (
    light: colors.water,
    dark: colors.data,
  ),
  secondary: (
    light: colors.black,
    dark: colors.white,
  ),
  tertiary: (
    light: colors.water,
    dark: colors.water,
  ),
  success: (
    light: colors.land,
    dark: colors.data,
  ),
  info: (
    light: colors.water,
    dark: colors.water,
  ),
  warning: (
    light: colors.data,
    dark: colors.data,
  ),
  danger: (
    light: rgb("#C8102E"),
    dark: rgb("#C8102E"),
  ),
  light: colors.light_grey,
  dark: colors.charcoal,
)

#let typography = (
  fonts: (
    (
      source: "bunny",
      family: "Arimo",
      weight: (
        400,
        700,
      ),
      style: (
        "normal",
        "italic",
      ),
    ),
    (
      source: "bunny",
      family: "Cousine",
      weight: (
        400,
        700,
      ),
      style: (
        "normal",
        "italic",
      ),
    ),
  ),
  base: (
    family: "Arimo",
  ),
  headings: (
    family: "Arimo",
    color: (
      light: colors.black,
      dark: colors.white,
    ),
  ),
  monospace: (
    family: "Cousine",
  ),
  monospace_inline: (
    color: (
      light: colors.black,
      dark: colors.white,
    ),
    background_color: (
      light: colors.light_grey,
      dark: colors.charcoal,
    ),
  ),
  monospace_block: (
    color: (
      light: colors.black,
      dark: colors.white,
    ),
    background_color: (
      light: colors.light_grey,
      dark: colors.charcoal,
    ),
  ),
  link: (
    decoration: "underline",
  ),
)

#let brand = (
  meta: (
    name: (
      full: "UK Centre for Ecology & Hydrology",
      short: "UKCEH",
    ),
    link: (
      home: "https://www.ceh.ac.uk/",
      github: "https://github.com/nerc-ceh",
      linkedin: "https://www.linkedin.com/company/uk-centre-for-ecology-hydrology/",
    ),
    description: "The UK Centre for Ecology & Hydrology (UKCEH) is a leading independent research institute dedicated to understanding and transforming how we interact with the natural world. With over 600 researchers, we tackle the urgent environmental challenges of our time, such as climate change and biodiversity loss. Our evidence-based insights empower governments, businesses, and communities to make informed decisions, shaping a future where both nature and people thrive.\n",
  ),
  logos: (
    images: (
      logo_light: (
        path: "logos/logo-light.svg",
        alt: "UK Centre for Ecology & Hydrology logo",
      ),
      logo_dark: (
        path: "logos/logo-dark.svg",
        alt: "UK Centre for Ecology & Hydrology logo",
      ),
      logo_light_png: (
        path: "logos/logo-light.png",
        alt: "UK Centre for Ecology & Hydrology logo",
      ),
      logo_dark_png: (
        path: "logos/logo-dark.png",
        alt: "UK Centre for Ecology & Hydrology logo",
      ),
      icon_light: (
        path: "logos/icon-light.png",
        alt: "UKCEH",
      ),
      icon_dark: (
        path: "logos/icon-dark.png",
        alt: "UKCEH",
      ),
      icon_mono: (
        path: "logos/icon.svg",
        alt: "UKCEH",
      ),
      logo_mono: (
        path: "logos/logo-mono.svg",
        alt: "UK Centre for Ecology & Hydrology logo",
      ),
      favicon: (
        path: "logos/favicon.svg",
        alt: "UKCEH",
      ),
    ),
    small: (
      light: "icon_light",
      dark: "icon_dark",
    ),
    medium: (
      light: "logo_light",
      dark: "logo_dark",
    ),
  ),
  colors: colors,
  roles: roles,
  typography: typography,
)

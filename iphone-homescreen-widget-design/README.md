# iphone-homescreen-widget-design

**The story behind it:** [Wdym no glow? Making Claude's iOS widgets pretty.](https://dariadroid.substack.com/p/wdym-no-glow-making-claudes-ios-widgets)

![Claude Home Screen widgets made with the skill: a lucky ace of hearts, an angel number, a holographic ribbon, liquid chrome, a Barcelona postcard and a Y2K countdown](../assets/iphone-homescreen-widget-design/widgets-collage.jpg)

A Claude skill for making **Claude Home Screen widgets** (iPhone and iPad) that look designed, not default: any Google
Font drawn as outlines, fine film grain, fluid mesh gradients, liquid chrome, holographic foil, retro photo posters and
tap paging, all within the widget runtime's limits.

It is a companion to Anthropic's built-in `iphone-widget-builder` skill, which handles building, checking and
publishing. This skill adds the art direction. Claude's widgets default to flat colour and 4 system fonts, but those
are style defaults, not limits. Most of the widgets above are drawn with paths, shapes and text only, no images.

<img src="../assets/iphone-homescreen-widget-design/holo-ribbon-tap.gif" alt="A holographic ribbon widget changing pose on each tap" width="640">

## Use it

1. Download this repo (**Code → Download ZIP**) and zip this `iphone-homescreen-widget-design` folder.
2. Add the zip to Claude as a custom skill.
3. Ask Claude for a Home Screen widget with a look. Claude uses this skill alongside its built-in widget builder.
   For example:
   - "A playing card widget that says today is your lucky day in Homemade Apple"
   - "A widget with a fine-grain mesh gradient in pastel pink and lilac"
   - "A holographic ribbon that changes pose when I tap it"
   - "A retro postcard widget from this photo"

## What's inside

| File | What it does |
|---|---|
| `SKILL.md` | Taste defaults, how to treat the checker's style warnings, the font method, runtime facts, the budget, web photos |
| `references/recipes.md` | Working code: film grain, soft color bands, chrome tube shading, holographic slices, a retro photo grade, tap paging |
| `scripts/font_to_paths.py` | Turns a font's letters into compact outline data plus a `draw()` helper, finds safe line spacing, writes a preview PNG |
| `scripts/measure_chars.mjs` | Counts characters, nodes and Path steps per widget size against the 400k budget |

## The font trick

Widgets only have 4 type designs (standard, rounded, serif, monospaced). The script takes any font file, for example
from `npm install @fontsource/homemade-apple`, and draws the exact text as filled Paths:

<img src="../assets/iphone-homescreen-widget-design/lucky-card-homemade-apple.jpg" alt="A playing card widget saying today is your lucky day in Homemade Apple, drawn as paths" width="480">

```bash
python3 scripts/font_to_paths.py homemade-apple-latin-400-normal.woff \
  --lines "today is your" "lucky day" --out glyphs.js --png preview.png
```

```js
SCRIPT.draw(["today is your", "lucky day"], 34, "#E58AB4", "today is your lucky day")   // a ZStack of Paths
```

Check each font's license (OFL and Apache fonts allow this). [Homemade Apple](https://fonts.google.com/specimen/Homemade+Apple)
by Font Diner is Apache License 2.0. The script ships no fonts.

## Requirements

- Claude with Home Screen widgets: the newest Claude app on iOS 26.4 or later.
- The script needs `fonttools`, plus `cairocffi` and `numpy` for the line spacing and the preview. All three install
  with pip in Claude's workspace.

## Notes

- Runtime limits and checker behavior are as observed in December 2026. If the checker says otherwise, it wins.
- It won't recreate someone else's artwork, cover or logo; it offers an original design instead.

## Credits

The postcard in the collage uses a photo of the Sagrada Família by ほっきー,
[CC0, via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:View_of_Sagrada_Familia_2026_corrected.jpg).

## License

MIT, see `LICENSE`.

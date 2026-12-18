# iphone-homescreen-widget-design

A Claude skill for making **Claude Home Screen widgets** (iPhone and iPad) that look designed, not default: any Google
Font drawn as outlines, fine film grain, fluid mesh gradients, liquid chrome, holographic foil, retro photo posters and
tap paging, all within the widget runtime's limits.

It is a companion to Anthropic's built-in `iphone-widget-builder` skill, which handles building, checking and
publishing. This skill adds the art direction.

The story behind it: [Wdym no glow? Making Claude's iOS widgets pretty.](https://dariadroid.substack.com/p/wdym-no-glow-making-claudes-ios-widgets)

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

```bash
python3 scripts/font_to_paths.py homemade-apple-latin-400-normal.woff \
  --lines "today is your" "lucky day" --out glyphs.js --png preview.png
```

```js
SCRIPT.draw(["today is your", "lucky day"], 34, "#E58AB4", "today is your lucky day")   // a ZStack of Paths
```

Check each font's license (OFL and Apache fonts allow this). Homemade Apple by Font Diner is Apache License 2.0. The
script ships no fonts.

## Requirements

- Claude with Home Screen widgets: the newest Claude app on iOS 26.4 or later.
- The script needs `fonttools`, plus `cairocffi` and `numpy` for the line spacing and the preview. All three install
  with pip in Claude's workspace.

## Install

Download or clone this repo, zip this `iphone-homescreen-widget-design` folder, and add it to Claude as a custom skill. Then ask for a widget with a look, for example "a playing card widget that says today is your
lucky day in Homemade Apple", and Claude uses this skill alongside the widget builder.

## Notes

- Runtime limits and checker behavior are as observed in December 2026. If the checker says otherwise, it wins.
- It won't recreate someone else's artwork, cover or logo; it offers an original design instead.

## License

MIT, see `LICENSE`.

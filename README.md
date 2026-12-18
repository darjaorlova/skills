# skills

**The story behind the widget skill:** [Wdym no glow? Making Claude's iOS widgets pretty.](https://dariadroid.substack.com/p/wdym-no-glow-making-claudes-ios-widgets)

![Claude Home Screen widgets made with the skill: a lucky ace of hearts, an angel number, a holographic ribbon, liquid chrome, a Barcelona postcard and a Y2K countdown](assets/widgets-collage.jpg)

Agent skills I build and use: each folder is one skill, with its own `SKILL.md` and README.

| Skill | What it does |
|---|---|
| [`iphone-homescreen-widget-design`](iphone-homescreen-widget-design/) | Design for Claude's Home Screen widgets on iPhone and iPad: any Google Font drawn as outlines, fine film grain, fluid gradients, liquid chrome, holographic foil, retro photo posters, tap paging and the 400k budget. A companion to Anthropic's built-in `iphone-widget-builder`. |

## iphone-homescreen-widget-design

Claude's widgets default to flat colour and 4 system fonts. Those are style defaults, not limits: this skill gives
Claude the recipes to go past them. Most of the widgets above are drawn with paths, shapes and text only, no images.

<img src="assets/holo-ribbon-tap.gif" alt="A holographic ribbon widget changing pose on each tap" width="640">

### Use it

1. Download this repo (**Code → Download ZIP**) and zip the `iphone-homescreen-widget-design` folder.
2. Add the zip to Claude as a custom skill.
3. Ask Claude for a Home Screen widget with a look. Claude uses this skill alongside its built-in widget builder.
   For example:
   - "A playing card widget that says today is your lucky day in Homemade Apple"
   - "A widget with a fine-grain mesh gradient in pastel pink and lilac"
   - "A holographic ribbon that changes pose when I tap it"
   - "A retro postcard widget from this photo"

You need the newest Claude app on iOS 26.4 or later.

### Custom fonts

Widgets only offer standard, rounded, serif and monospaced type. The skill's script turns any font's letters into
paths, so the widget draws the text as shapes:

<img src="assets/lucky-card-homemade-apple.jpg" alt="A playing card widget saying today is your lucky day in Homemade Apple, drawn as paths" width="480">

The example uses [Homemade Apple](https://fonts.google.com/specimen/Homemade+Apple) by Font Diner, licensed under the
Apache License 2.0. This repo ships no font files: the script reads a font you install. Check each font's license
before you trace it; OFL and Apache fonts allow this.

More in the [skill's README](iphone-homescreen-widget-design/).

## Credits

The postcard in the collage uses a photo of the Sagrada Família by ほっきー,
[CC0, via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:View_of_Sagrada_Familia_2026_corrected.jpg).

## License

MIT, see `LICENSE`, unless a skill's folder says otherwise.
